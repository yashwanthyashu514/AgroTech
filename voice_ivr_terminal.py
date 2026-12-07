"""
AgroTech Kisan Voice IVR Terminal CLI.
Run directly from any terminal:
    python voice_ivr_terminal.py
    python voice_ivr_terminal.py --state "Jammu & Kashmir" --district Srinagar
    python voice_ivr_terminal.py --state Karnataka --district Haveri --speak

Supports:
  - All Indian States & Karnataka 30 Districts with regional dialect adaptation
  - Automatic language detection & vice-versa replies (Kannada, Kashmiri/Urdu,
    Hindi, Tamil, Telugu, Marathi, Malayalam, Punjabi, Gujarati, Bengali, English)
  - Cylinder-booking style DTMF keypad digits (0-9, *, #) + free conversational queries
  - Live SQLite wallet metering (Rs 100 = 100 Minutes @ Rs 1.00/min) + /recharge
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from backend.app.db.database import SessionLocal, init_db
from backend.app.db.models import VoiceCallSession
from backend.app.model_loader import registry
from backend.app.routers.ivr_router import _get_or_create_wallet
from backend.app.services.ivr_agent import (
    LANGUAGE_PROFILES,
    STATE_LANGUAGE_REGISTRY,
    _generate_booking_ref,
    get_welcome_prompt,
    process_ivr_turn,
    resolve_region,
)


def _speak_aloud_if_enabled(text: str, enabled: bool) -> None:
    if not enabled or not text:
        return
    try:
        import pyttsx3  # type: ignore
        eng = pyttsx3.init()
        eng.say(text[:350])
        eng.runAndWait()
    except Exception:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="AgroTech Kisan Voice IVR Terminal Helpline")
    parser.add_argument("--state", default=None, help="Indian State (e.g. Karnataka, Jammu & Kashmir)")
    parser.add_argument("--district", default=None, help="District name (e.g. Haveri, Davanagere, Srinagar)")
    parser.add_argument("--lang", default=None, help="Override language code (kn, ur, hi, ta, te, mr, en)")
    parser.add_argument("--wallet", default="default_farmer", help="Wallet ID")
    parser.add_argument("--speak", action="store_true", help="Read IVR responses aloud via pyttsx3 if installed")
    args = parser.parse_args()

    init_db()
    if not registry._loaded:
        print("Loading AgroTech ML weather & crop models...")
        registry.load()

    print("\n" + "=" * 72)
    print("AGROTECH KISAN VOICE IVR HELPLINE — TERMINAL EDITION")
    print("=" * 72)

    state_in = args.state
    dist_in = args.district
    if not state_in:
        states = list(STATE_LANGUAGE_REGISTRY.keys())
        print("Available States:")
        for idx, s in enumerate(states, 1):
            print(f"  {idx:2d}. {s} (Default: {LANGUAGE_PROFILES[STATE_LANGUAGE_REGISTRY[s]['default_lang']]['name']})")
        choice = input("\nSelect State number or name [Karnataka]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(states):
            state_in = states[int(choice) - 1]
        elif choice:
            state_in = choice
        else:
            state_in = "Karnataka"

    region_preview = resolve_region(state_in, dist_in, args.lang)
    if not dist_in:
        dists = STATE_LANGUAGE_REGISTRY[region_preview["state"]]["districts"]
        print(f"\nDistricts in {region_preview['state']}: {', '.join(dists)}")
        d_choice = input(f"Enter District [{dists[0]}]: ").strip()
        dist_in = d_choice or dists[0]

    region = resolve_region(state_in, dist_in, args.lang)

    db = SessionLocal()
    try:
        wallet = _get_or_create_wallet(db, args.wallet)
        if wallet.balance_rupees <= 0:
            print("\nWallet balance is Rs 0.00. Auto-applying starter Rs 100 (100 Minutes) pack? [y/N]")
            if input("> ").strip().lower() == "y":
                wallet.balance_rupees = 100.0
                db.commit()
            else:
                print("Exiting due to zero call credits.")
                return

        booking_ref = _generate_booking_ref()
        call_id = str(uuid.uuid4())
        sess = VoiceCallSession(
            call_id=call_id,
            wallet_id=wallet.wallet_id,
            booking_ref=booking_ref,
            state_name=region["state"],
            district=region["district"],
            detected_lang=region["active_lang"],
            speech_locale=region["speech_locale"],
            channel="terminal_cli",
            ivr_stage="MAIN_MENU",
            status="active",
        )
        wallet.total_calls += 1
        db.add(sess)
        db.commit()

        disp, spk = get_welcome_prompt(region, wallet.balance_rupees, booking_ref)
        print("\n" + "-" * 72)
        print(f"REGION  : {region['district']}, {region['state']} ({region['dialect_note']})")
        print(f"CREDITS : Rs {wallet.balance_rupees:.2f} ({wallet.balance_rupees:.0f} Minutes @ Rs 1.00/min)")
        print(f"CALL REF: {booking_ref}")
        print("-" * 72)
        print(f"\n[IVR ({region['speech_locale']})]:\n{disp}\n")
        _speak_aloud_if_enabled(spk, args.speak)

        t_start = time.time()
        hist = [{"sender": "ivr", "text": disp, "lang": region["active_lang"]}]

        print("Instructions: Enter DTMF digit (1,2,3,4,9,0,*,#) OR type in any language.")
        print("Commands: '/recharge 100' to add credits, 'quit' or '#' to end call.\n")

        while True:
            try:
                user_in = input(f"[Caller | {region['district']}] > ").strip()
            except (EOFError, KeyboardInterrupt):
                user_in = "#"

            if not user_in:
                continue
            if user_in.lower() in ("quit", "exit"):
                user_in = "#"

            if user_in.lower().startswith("/recharge"):
                parts = user_in.split()
                amt = float(parts[1]) if len(parts) > 1 and parts[1].replace(".", "", 1).isdigit() else 100.0
                wallet.balance_rupees = round(wallet.balance_rupees + amt, 2)
                db.commit()
                print(f"[Wallet] Added Rs {amt:.2f}. New Balance: Rs {wallet.balance_rupees:.2f} ({wallet.balance_rupees:.0f} min)\n")
                continue

            is_digit = user_in in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "*", "#")
            turn_res = process_ivr_turn(
                state_name=region["state"],
                district=region["district"],
                active_lang=region["active_lang"],
                booking_ref=booking_ref,
                balance_rs=wallet.balance_rupees,
                digit=user_in if is_digit else None,
                transcript=None if is_digit else user_in,
            )

            # Update billing (minimum 15s interactive increment)
            elapsed_turn = 15
            mins_used = elapsed_turn / 60.0
            cost = min(wallet.balance_rupees, round(mins_used * wallet.rate_per_minute_rs, 4))
            wallet.balance_rupees = round(max(0.0, wallet.balance_rupees - cost), 4)
            wallet.total_minutes_used = round(wallet.total_minutes_used + mins_used, 4)
            sess.duration_seconds += elapsed_turn
            sess.credits_deducted_rs = round(sess.credits_deducted_rs + cost, 4)
            sess.detected_lang = turn_res["detected_lang"]
            sess.speech_locale = turn_res["speech_locale"]
            sess.ivr_stage = turn_res["ivr_stage"]
            region = turn_res["region"]

            hist.append({"sender": "caller", "text": user_in, "lang": turn_res["detected_lang"]})
            hist.append({"sender": "ivr", "text": turn_res["reply"], "lang": turn_res["detected_lang"]})
            sess.transcript_json = json.dumps(hist, ensure_ascii=False)
            db.commit()

            lang_label = LANGUAGE_PROFILES.get(turn_res["detected_lang"], {}).get("name", turn_res["detected_lang"])
            print(f"\n[IVR | Detected: {lang_label} ({turn_res['speech_locale']}) | Bal: Rs {wallet.balance_rupees:.2f}]:")
            print(turn_res["reply"] + "\n")
            _speak_aloud_if_enabled(turn_res["speakable_reply"], args.speak)

            if turn_res["should_end"]:
                sess.status = "completed"
                sess.ended_at = datetime.now(timezone.utc)
                db.commit()
                break

        wall_secs = max(sess.duration_seconds, int(time.time() - t_start))
        print("=" * 72)
        print(f"CALL ENDED · Ref: {booking_ref} · Duration: {wall_secs}s · Deducted: Rs {sess.credits_deducted_rs:.2f} · Remaining: Rs {wallet.balance_rupees:.2f}")
        print("=" * 72)
    finally:
        db.close()


if __name__ == "__main__":
    main()
