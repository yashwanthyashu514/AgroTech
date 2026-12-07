import React, { useState, useEffect, useRef } from 'react';

const KARNATAKA_DISTRICTS = [
  'Bagalkot', 'Ballari', 'Belagavi', 'Bengaluru Rural', 'Bengaluru Urban',
  'Bidar', 'Chamarajanagar', 'Chikkaballapura', 'Chikkamagaluru', 'Chitradurga',
  'Dakshina Kannada', 'Davanagere', 'Dharwad', 'Gadag', 'Hassan',
  'Haveri', 'Kalaburagi', 'Kodagu', 'Kolar', 'Koppal',
  'Mandya', 'Mysuru', 'Raichur', 'Ramanagara', 'Shivamogga',
  'Tumakuru', 'Udupi', 'Uttara Kannada', 'Vijayapura', 'Yadgir'
];

const makeUuid = () =>
  (typeof crypto !== 'undefined' && crypto.randomUUID)
    ? crypto.randomUUID()
    : `req-${Date.now()}-${Math.random().toString(16).slice(2)}`;

export function AIAssistantPage() {
  const [lang, setLang] = useState('kn'); // 'kn' | 'en' | 'hi'
  const [district, setDistrict] = useState('Davanagere');
  const [conversationId, setConversationId] = useState(null);
  const [historyList, setHistoryList] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loadingCount, setLoadingCount] = useState(0);
  const [activeFeature, setActiveFeature] = useState(null);
  const [recording, setRecording] = useState(false);
  const [voiceCallActive, setVoiceCallActive] = useState(false);
  const [speakingIdx, setSpeakingIdx] = useState(null);

  // Soil modal state (supports Photo + PDF Report + Manual NPK values)
  const [showSoilModal, setShowSoilModal] = useState(false);
  const [soilForm, setSoilForm] = useState({ crop: 'maize', ph: '6.8', n: '240', p: '22', k: '190', oc: '0.45' });

  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const soilDocInputRef = useRef(null);
  const recognitionRef = useRef(null);
  const voiceCallRef = useRef(false);
  const conversationIdRef = useRef(null);

  useEffect(() => {
    voiceCallRef.current = voiceCallActive;
  }, [voiceCallActive]);

  useEffect(() => {
    conversationIdRef.current = conversationId;
  }, [conversationId]);

  const loading = loadingCount > 0;

  const greetings = {
    kn: {
      title: 'ನಮಸ್ಕಾರ! ನಿಮ್ಮ AI ಕೃಷಿ ಸಹಾಯಕ್ಕೆ ಸುಸ್ವಾಗತ.',
      sub: 'ನಾನು ಸಸ್ಯಗಳನ್ನು ಗುರುತಿಸಲು, ಬೆಳೆ ರೋಗಗಳನ್ನು ಪತ್ತೆಹಚ್ಚಲು, ಮಣ್ಣಿನ ವರದಿಗಳನ್ನು ವಿಶ್ಲೇಷಿಸಲು ಮತ್ತು ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಗಳಿಗೆ ಉತ್ತರಿಸಲು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.',
      placeholder: 'ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆ ಕೇಳಿ...',
    },
    en: {
      title: 'Namaskara! Welcome to your Agriculture AI Assistant.',
      sub: 'I can help you identify plants, diagnose possible crop diseases, analyse soil reports and answer agricultural questions.',
      placeholder: 'Ask your agriculture question...',
    },
    hi: {
      title: 'नमस्कार! आपके AI कृषि सहायक में आपका स्वागत है।',
      sub: 'मैं पौधों की पहचान करने, फसल रोगों का निदान करने, मिट्टी की रिपोर्ट का विश्लेषण करने और आपके कृषि प्रश्नों के उत्तर देने में मदद कर सकता हूँ।',
      placeholder: 'अपना कृषि प्रश्न पूछें...',
    }
  };

  const featureCards = [
    {
      id: 'identify_plant',
      tag: 'VISION · PLANT',
      title: { kn: 'ಸಸ್ಯ ಗುರುತಿಸಿ', en: 'Identify plant', hi: 'पौधे पहचानें' },
      desc: { kn: 'ಫೋಟೋ ಮೂಲಕ ಬೆಳೆ ಮತ್ತು ಜಾತಿ ಪತ್ತೆ', en: 'Identify crop & plant species from photo', hi: 'फोटो से पौधे व फसल की पहचान' },
      type: 'photo'
    },
    {
      id: 'detect_disease',
      tag: 'VISION · DISEASE',
      title: { kn: 'ರೋಗ ಪತ್ತೆಹಚ್ಚಿ', en: 'Detect disease', hi: 'रोग का पता लगाएं' },
      desc: { kn: 'ಎಲೆ ಕಲೆ, ಕರಕಲು, ಬ್ಲೈಟ್ ಪರೀಕ್ಷೆ & ಔಷಧ', en: 'Analyse leaf symptoms & get treatment', hi: 'पत्तियों के रोग की जांच व उपचार' },
      type: 'photo'
    },
    {
      id: 'analyse_soil',
      tag: 'SOIL · LAB & PHOTO',
      title: { kn: 'ಮಣ್ಣು ವಿಶ್ಲೇಷಣೆ', en: 'Analyse soil', hi: 'मिट्टी विश्लेषण' },
      desc: { kn: 'ಮಣ್ಣಿನ ಫೋಟೋ, PDF ಅಥವಾ ಮಣ್ಣು ಪರೀಕ್ಷೆ ವರದಿ', en: 'Soil photo, PDF card & NPK report', hi: 'मिट्टी फोटो, PDF या सॉइल टेस्ट कार्ड' },
      type: 'soil'
    },
    {
      id: 'identify_pests',
      tag: 'VISION · PEST IPM',
      title: { kn: 'ಕೀಟ ಗುರುತಿಸಿ', en: 'Identify pests', hi: 'कीट पहचानें' },
      desc: { kn: 'ಹುಳು, ನುಸಿ, ಮಿತ್ರ ಕೀಟ & IPM ನಿಯಂತ್ರಣ', en: 'Insect pests, beneficials & IPM remedies', hi: 'कीट पहचान व रोकथाम उपाय' },
      type: 'photo'
    },
    {
      id: 'weather_advice',
      tag: 'AGROMET · 7 DAYS',
      title: { kn: 'ಹವಾಮಾನ ಸಲಹೆ', en: 'Weather advice', hi: 'मौसम सलाह' },
      desc: { kn: '7 ದಿನಗಳ ಮಳೆ ಮುನ್ಸೂಚನೆ & ಕೃಷಿ ಸಲಹೆ', en: '7-day live forecast & farming advisory', hi: '7 दिनों का मौसम व कृषि सलाह' },
      type: 'action'
    },
    {
      id: 'ask_ai',
      tag: 'KNOWLEDGE · RAG',
      title: { kn: 'ಕೃಷಿ AI ಪ್ರಶ್ನಿಸಿ', en: 'Ask agriculture AI', hi: 'कृषि AI से पूछें' },
      desc: { kn: 'ಸಬ್ಸಿಡಿ, ಮಾರುಕಟ್ಟೆ ದರ, ಕೃಷಿ ಪ್ರಶ್ನೋತ್ತರ', en: 'ICAR RAG, APMC prices & govt schemes', hi: 'सरकारी योजनाएं, मंडी भाव व सलाह' },
      type: 'chat'
    }
  ];

  const loadConversations = async () => {
    try {
      const res = await fetch('/api/v1/conversations');
      if (res.ok) {
        const data = await res.json();
        setHistoryList(data.conversations || []);
      }
    } catch {
      // Ignore offline history fetch error
    }
  };

  const resetWelcome = (overrideLang = lang, overrideDist = district) => {
    const welcomeText = overrideLang === 'kn'
      ? `ನಮಸ್ಕಾರ! ನಾನು ನಿಮ್ಮ ರೈತಣ್ಣ (Raithanna) - ಕರ್ನಾಟಕ ಕೃಷಿ AI ಸಹಾಯಕ.\nಬೆಳೆ ರೋಗ, ಸಸ್ಯ ಗುರುತಿಸುವಿಕೆ, ಮಣ್ಣು ಪರೀಕ್ಷೆ, ಇಂದಿನ ಹವಾಮಾನ (${overrideDist}) ಅಥವಾ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಕುರಿತು ಪ್ರಶ್ನೆ ಕೇಳಿ ಅಥವಾ ಫೋಟೋ ಅಪ್ಲೋಡ್ ಮಾಡಿ.`
      : overrideLang === 'hi'
      ? `नमस्कार! मैं आपका कृषि AI सहायक रायतण्णा हूँ।\nफसल रोग, पौधे की पहचान, मिट्टी परीक्षण, मौसम पूर्वानुमान (${overrideDist}) या सरकारी योजनाओं के बारे में पूछें या फोटो अपलोड करें।`
      : `Namaskara! I am your Raithanna - Karnataka Agriculture AI Assistant.\nAsk any farming question, check weather (${overrideDist}), or upload plant, pest, and soil photos or PDF Soil Health Cards.`;

    setMessages([
      {
        id: 'welcome',
        sender: 'bot',
        text: welcomeText,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        chips: overrideLang === 'kn'
          ? ['ಇಂದಿನ ಹವಾಮಾನ', 'ಬೆಳೆ ರೋಗ ಪರೀಕ್ಷೆ', 'ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು', 'ಮಾರುಕಟ್ಟೆ ಎಪಿಎಂಸಿ ದರ']
          : ['Today Weather', 'Leaf Disease Check', 'Govt Schemes', 'APMC Mandi Rates']
      }
    ]);
  };

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    if (!conversationId) {
      resetWelcome(lang, district);
    }
  }, [lang, district]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loadingCount]);

  // Continuous Voice Call + Single Mic SpeechRecognition setup
  const startListeningOnce = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert(lang === 'kn' ? 'ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಬೆಂಬಲಿತವಾಗಿಲ್ಲ.' : 'Speech recognition is not supported in this browser.');
      setVoiceCallActive(false);
      return;
    }
    try {
      const recognition = new SpeechRecognition();
      recognition.continuous = false;
      recognition.interimResults = false;
      recognition.lang = lang === 'kn' ? 'kn-IN' : (lang === 'hi' ? 'hi-IN' : 'en-IN');

      recognition.onresult = (e) => {
        const transcript = e.results?.[0]?.[0]?.transcript || '';
        setRecording(false);
        if (transcript.trim()) {
          if (voiceCallRef.current) {
            handleVoiceCallTurn(transcript.trim());
          } else {
            setInput(transcript.trim());
            handleSend(transcript.trim());
          }
        } else if (voiceCallRef.current) {
          startListeningOnce();
        }
      };

      recognition.onerror = () => {
        setRecording(false);
      };

      recognition.onend = () => {
        setRecording(false);
      };

      recognitionRef.current = recognition;
      recognition.start();
      setRecording(true);
    } catch {
      setRecording(false);
    }
  };

  const toggleVoiceRecording = () => {
    if (window.speechSynthesis) {
      window.speechSynthesis.cancel();
      setSpeakingIdx(null);
    }
    if (recording && recognitionRef.current) {
      recognitionRef.current.stop();
      setRecording(false);
    } else {
      startListeningOnce();
    }
  };

  const toggleVoiceCallMode = () => {
    if (voiceCallActive) {
      setVoiceCallActive(false);
      voiceCallRef.current = false;
      if (recognitionRef.current) recognitionRef.current.stop();
      if (window.speechSynthesis) window.speechSynthesis.cancel();
      setRecording(false);
      setSpeakingIdx(null);
    } else {
      setVoiceCallActive(true);
      voiceCallRef.current = true;
      startListeningOnce();
    }
  };

  const speakText = (text, idx, autoListenNext = false) => {
    if (!window.speechSynthesis) {
      if (autoListenNext && voiceCallRef.current) startListeningOnce();
      return;
    }
    if (!autoListenNext && speakingIdx === idx) {
      window.speechSynthesis.cancel();
      setSpeakingIdx(null);
      return;
    }
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/[*_#`~[\]]/g, '').replace(/https?:\/\/\S+/g, '');
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.lang = lang === 'kn' ? 'kn-IN' : (lang === 'hi' ? 'hi-IN' : 'en-IN');
    utterance.rate = 0.98;
    utterance.onend = () => {
      setSpeakingIdx(null);
      if (autoListenNext && voiceCallRef.current) {
        startListeningOnce();
      }
    };
    utterance.onerror = () => setSpeakingIdx(null);
    setSpeakingIdx(idx);
    window.speechSynthesis.speak(utterance);
  };

  const handleVoiceCallTurn = async (transcript) => {
    const uMsg = {
      id: makeUuid(),
      sender: 'user',
      text: `[VOICE] ${transcript}`,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, uMsg]);
    setLoadingCount(c => c + 1);
    try {
      const res = await fetch('/api/v1/voice/converse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          transcript,
          conversation_id: conversationIdRef.current,
          district,
          lang
        })
      });
      const data = await res.json();
      if (data.conversation_id) setConversationId(data.conversation_id);
      const botMsg = {
        id: data.message_id || makeUuid(),
        sender: 'bot',
        text: data.reply,
        chips: data.chips || [],
        sources: data.sources || [],
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => {
        const next = [...prev, botMsg];
        speakText(data.speakable_reply || data.reply, next.length - 1, true);
        return next;
      });
      loadConversations();
    } catch {
      setMessages(prev => [...prev, {
        id: makeUuid(),
        sender: 'bot',
        text: lang === 'kn' ? 'ಧ್ವನಿ ಸಂವಹನ ದೋಷವಾಗಿದೆ.' : 'Voice conversation error. Please speak again.',
        time: 'now'
      }]);
    } finally {
      setLoadingCount(c => Math.max(0, c - 1));
    }
  };

  const renderMessageContent = (rawText, sender = 'bot') => {
    if (!rawText) return null;
    const isUser = sender === 'user';
    const accentColor = isUser ? '#e9ded0' : '#4a492b';
    const bodyColor = isUser ? '#fcfaf6' : '#242314';
    const lines = rawText.split('\n');
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        {lines.map((line, lIdx) => {
          if (!line.trim()) return <div key={lIdx} style={{ height: '6px' }} />;
          if (line.startsWith('[') && line.includes(']:')) {
            const closingIdx = line.indexOf(']:');
            return (
              <div key={lIdx} style={{ lineHeight: 1.5 }}>
                <span style={{ fontWeight: 700, color: accentColor, marginRight: '6px' }}>{line.substring(0, closingIdx + 2)}</span>
                <span style={{ color: bodyColor }}>{line.substring(closingIdx + 2)}</span>
              </div>
            );
          }
          const parts = line.split(/(\*\*.*?\*\*)/g);
          return (
            <div key={lIdx} style={{ lineHeight: 1.5 }}>
              {parts.map((part, pIdx) => {
                if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
                  return <strong key={pIdx} style={{ color: accentColor, fontWeight: 700 }}>{part.slice(2, -2)}</strong>;
                }
                return <span key={pIdx} style={{ color: bodyColor }}>{part}</span>;
              })}
            </div>
          );
        })}
      </div>
    );
  };

  const handleCardClick = (card) => {
    setActiveFeature(card.id);
    if (card.type === 'photo') {
      fileInputRef.current?.click();
    } else if (card.type === 'soil') {
      setShowSoilModal(true);
    } else if (card.id === 'weather_advice') {
      executeFeatureRequest('weather_advice', null, `What is the 7-day weather forecast and agromet advisory for ${district}?`);
    } else {
      const prompt = lang === 'kn'
        ? `${card.title.kn} ಕುರಿತು ಕರ್ನಾಟಕದ ಪ್ರಸ್ತುತ ಮಾಹಿತಿ ತಿಳಿಸಿ.`
        : `${card.title.en} advice for ${district} district, Karnataka.`;
      handleSend(prompt);
    }
  };

  const handleFileUpload = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const feature = activeFeature || 'detect_disease';
    const imageRequestId = makeUuid();

    const userMsg = {
      id: makeUuid(),
      imageRequestId,
      sender: 'user',
      text: `[${feature.toUpperCase()}] ${file.name}`,
      previewUrl: URL.createObjectURL(file),
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, userMsg]);
    executeFeatureRequest(feature, file, null, imageRequestId);
    e.target.value = '';
  };

  const executeFeatureRequest = async (featureId, file, customMsg, explicitImgReqId = null) => {
    setLoadingCount(c => c + 1);
    const imgReqId = explicitImgReqId || makeUuid();
    const formData = new FormData();
    formData.append('feature_id', featureId);
    formData.append('district', district);
    formData.append('lang', lang);
    formData.append('image_request_id', imgReqId);
    if (conversationIdRef.current) formData.append('conversation_id', conversationIdRef.current);
    if (file) formData.append('file', file);
    if (customMsg) formData.append('message', customMsg);

    try {
      const res = await fetch('/api/v1/plugin/raithanna/feature-action', {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.conversation_id) setConversationId(data.conversation_id);
      const diag = data.diagnosis || {};
      setMessages(prev => [
        ...prev,
        {
          id: data.message_id || makeUuid(),
          imageRequestId: data.image_request_id || imgReqId,
          sender: 'bot',
          text: data.reply,
          confidencePct: diag.confidence_pct,
          alternatives: diag.alternatives,
          sources: data.sources || diag.sources || [],
          chips: data.chips || [],
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
      loadConversations();
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          id: makeUuid(),
          sender: 'bot',
          text: lang === 'kn' ? 'ಕ್ಷಮಿಸಿ, ವಿನಂತಿ ಪ್ರಕ್ರಿಯೆಯಲ್ಲಿ ದೋಷವಾಗಿದೆ. ದಯವಿಟ್ಟು ಪುನಃ ಪ್ರಯತ್ನಿಸಿ.' : 'Request processing error. Please retry.',
          retryPayload: { type: 'feature', featureId, file, customMsg, imgReqId },
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      setLoadingCount(c => Math.max(0, c - 1));
    }
  };

  const handleSoilSubmit = () => {
    setShowSoilModal(false);
    const userMsg = {
      id: makeUuid(),
      sender: 'user',
      text: `Soil Lab Report (${soilForm.crop}): pH=${soilForm.ph}, N=${soilForm.n}, P=${soilForm.p}, K=${soilForm.k}, OC=${soilForm.oc}%`,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, userMsg]);
    setLoadingCount(c => c + 1);

    const formData = new FormData();
    formData.append('feature_id', 'analyse_soil');
    formData.append('district', district);
    formData.append('lang', lang);
    formData.append('crop', soilForm.crop);
    formData.append('soil_ph', soilForm.ph);
    formData.append('soil_n', soilForm.n);
    formData.append('soil_p', soilForm.p);
    formData.append('soil_k', soilForm.k);
    formData.append('soil_oc', soilForm.oc);
    if (conversationIdRef.current) formData.append('conversation_id', conversationIdRef.current);

    fetch('/api/v1/plugin/raithanna/feature-action', { method: 'POST', body: formData })
      .then(r => r.json())
      .then(data => {
        if (data.conversation_id) setConversationId(data.conversation_id);
        setMessages(prev => [
          ...prev,
          {
            id: data.message_id || makeUuid(),
            sender: 'bot',
            text: data.reply,
            chips: data.chips || [],
            sources: data.sources || [],
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
          }
        ]);
        loadConversations();
      })
      .catch(() => {
        setMessages(prev => [...prev, { id: makeUuid(), sender: 'bot', text: 'Soil analysis error.', time: 'now' }]);
      })
      .finally(() => setLoadingCount(c => Math.max(0, c - 1)));
  };

  const handleSoilDocumentUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setShowSoilModal(false);
    const imgReqId = makeUuid();
    const isImage = /\.(jpg|jpeg|png|webp|bmp)$/i.test(file.name);

    setMessages(prev => [
      ...prev,
      {
        id: makeUuid(),
        imageRequestId: imgReqId,
        sender: 'user',
        text: `${isImage ? '[SOIL PHOTO]' : '[SOIL REPORT]'} ${file.name}`,
        previewUrl: isImage ? URL.createObjectURL(file) : undefined,
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      }
    ]);
    executeFeatureRequest('analyse_soil', file, null, imgReqId);
    e.target.value = '';
  };

  const handleSend = async (customText) => {
    const textToSend = customText || input;
    if (!textToSend.trim()) return;

    const userMsg = {
      id: makeUuid(),
      sender: 'user',
      text: textToSend,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    setMessages(prev => [...prev, userMsg]);
    if (!customText) setInput('');
    setLoadingCount(c => c + 1);

    try {
      const res = await fetch('/api/v1/plugin/raithanna/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: textToSend,
          district,
          lang,
          conversation_id: conversationIdRef.current
        })
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      if (data.conversation_id) setConversationId(data.conversation_id);
      setMessages(prev => [
        ...prev,
        {
          id: data.message_id || makeUuid(),
          sender: 'bot',
          text: data.reply,
          chips: data.chips || [],
          sources: data.sources || [],
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
      loadConversations();
    } catch {
      setMessages(prev => [
        ...prev,
        {
          id: makeUuid(),
          sender: 'bot',
          text: lang === 'kn' ? 'ಸಂಪರ್ಕ ದೋಷವಾಗಿದೆ.' : 'Connection error. Please retry.',
          retryPayload: { type: 'chat', text: textToSend },
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      setLoadingCount(c => Math.max(0, c - 1));
    }
  };

  const openSavedConversation = async (cid) => {
    try {
      const res = await fetch(`/api/v1/conversations/${cid}`);
      if (!res.ok) return;
      const data = await res.json();
      setConversationId(cid);
      const imgMap = {};
      (data.image_analyses || []).forEach(im => {
        imgMap[im.image_request_id] = im;
      });
      const loadedMsgs = (data.messages || []).map(m => {
        const im = m.image_request_id ? imgMap[m.image_request_id] : null;
        return {
          id: m.id,
          sender: m.sender,
          text: m.text,
          imageRequestId: m.image_request_id,
          confidencePct: im ? im.confidence : undefined,
          sources: m.sources || [],
          time: m.created_at ? new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''
        };
      });
      setMessages(loadedMsgs.length ? loadedMsgs : []);
      setShowHistory(false);
    } catch {
      // ignore
    }
  };

  const startNewChat = () => {
    setConversationId(null);
    conversationIdRef.current = null;
    resetWelcome(lang, district);
    setShowHistory(false);
  };

  return (
    <div style={{ maxWidth: '1120px', margin: '0 auto', padding: '1.25rem 1rem 5rem' }}>
      <input
        type="file"
        accept="image/*"
        capture="environment"
        ref={fileInputRef}
        style={{ display: 'none' }}
        onChange={handleFileUpload}
      />
      <input
        type="file"
        accept="image/*,.pdf,.txt,.csv,.json"
        ref={soilDocInputRef}
        style={{ display: 'none' }}
        onChange={handleSoilDocumentUpload}
      />

      {/* Top Banner */}
      <div style={{
        display: 'flex', flexWrap: 'wrap', justifyContent: 'space-between',
        alignItems: 'center', gap: '1rem', marginBottom: '1.25rem',
        padding: '1.05rem 1.35rem', background: 'linear-gradient(135deg, #4a492b 0%, #35341f 100%)',
        border: '2px solid #b89446', borderRadius: '16px',
        boxShadow: '0 6px 20px rgba(36, 35, 20, 0.2)'
      }}>
        <div>
          <h1 style={{ fontSize: '1.35rem', fontWeight: 800, color: '#fcfaf6', margin: 0 }}>
            {greetings[lang].title}
          </h1>
          <p style={{ margin: '4px 0 0', fontSize: '0.84rem', color: '#e9ded0' }}>
            {greetings[lang].sub}
          </p>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={() => setShowHistory(v => !v)}
            style={{
              background: 'rgba(252, 250, 246, 0.14)', color: '#fcfaf6', border: '1.5px solid #b89446',
              borderRadius: '8px', padding: '6px 10px', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer'
            }}
          >
            {lang === 'kn' ? 'ಇತಿಹಾಸ' : 'History'} ({historyList.length})
          </button>
          <button
            onClick={startNewChat}
            style={{
              background: '#bcaa94', color: '#242314', border: '1.5px solid #b89446',
              borderRadius: '8px', padding: '6px 10px', fontSize: '0.8rem', fontWeight: 700, cursor: 'pointer'
            }}
          >
            + {lang === 'kn' ? 'ಹೊಸ ಚಾಟ್' : 'New Chat'}
          </button>

          <select
            value={district}
            onChange={e => setDistrict(e.target.value)}
            style={{
              background: '#35341f', color: '#fcfaf6', border: '1.5px solid #b89446',
              borderRadius: '8px', padding: '6px 10px', fontSize: '0.85rem', fontWeight: 600
            }}
          >
            {KARNATAKA_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
          </select>

          <div style={{ display: 'flex', background: '#35341f', borderRadius: '8px', border: '1.5px solid #b89446', padding: 2 }}>
            {[
              { code: 'kn', label: 'ಕನ್ನಡ' },
              { code: 'en', label: 'English' },
              { code: 'hi', label: 'हिंदी' }
            ].map(l => (
              <button
                key={l.code}
                onClick={() => setLang(l.code)}
                style={{
                  background: lang === l.code ? '#bcaa94' : 'transparent',
                  color: lang === l.code ? '#242314' : '#e9ded0',
                  border: 'none', padding: '5px 10px', borderRadius: '6px',
                  cursor: 'pointer', fontSize: '0.8rem', fontWeight: 700
                }}
              >
                {l.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Saved Conversations Drawer */}
      {showHistory && (
        <div style={{
          marginBottom: '1rem', padding: '0.9rem 1.1rem', background: '#fcfaf6',
          border: '1.5px solid #242314', borderRadius: '12px', boxShadow: '0 4px 16px rgba(36, 35, 20, 0.12)'
        }}>
          <div style={{ fontWeight: 700, color: '#4a492b', marginBottom: '8px', fontSize: '0.9rem' }}>
            Saved Conversations ({historyList.length})
          </div>
          {historyList.length === 0 ? (
            <div style={{ fontSize: '0.82rem', color: '#6e6552' }}>No previous conversations saved yet.</div>
          ) : (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {historyList.slice(0, 12).map(h => (
                <button
                  key={h.id}
                  onClick={() => openSavedConversation(h.id)}
                  style={{
                    background: h.id === conversationId ? '#4a492b' : '#efe7dc',
                    border: '1.5px solid #242314',
                    color: h.id === conversationId ? '#fcfaf6' : '#242314', borderRadius: '8px', padding: '6px 10px',
                    fontSize: '0.78rem', cursor: 'pointer', maxWidth: '220px', fontWeight: 600,
                    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap'
                  }}
                >
                  {h.title || h.district}
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* 6 Feature Cards */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
        gap: '0.8rem',
        marginBottom: '1.25rem'
      }}>
        {featureCards.map(c => (
          <button
            key={c.id}
            onClick={() => handleCardClick(c)}
            style={{
              background: 'linear-gradient(145deg, #fcfaf6 0%, #efe7dc 100%)',
              border: '1.5px solid #242314',
              borderRadius: '14px',
              padding: '0.95rem 1rem',
              textAlign: 'center',
              cursor: 'pointer',
              display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: '5px',
              minHeight: '92px', boxShadow: '0 4px 12px rgba(36, 35, 20, 0.08), inset 0 0 0 1px rgba(184, 148, 70, 0.3)'
            }}
          >
            <span style={{ fontSize: '0.68rem', fontWeight: 800, letterSpacing: '0.08em', color: '#4a492b', border: '1px solid #b89446', padding: '1px 7px', borderRadius: '4px', background: '#fcfaf6' }}>{c.tag}</span>
            <div style={{ fontWeight: 700, fontSize: '0.95rem', color: '#242314' }}>{c.title[lang]}</div>
            <div style={{ fontSize: '0.74rem', color: '#6e6552', lineHeight: 1.25 }}>{c.desc[lang]}</div>
          </button>
        ))}
      </div>

      {/* Live Voice Call Banner */}
      {voiceCallActive && (
        <div style={{
          marginBottom: '0.85rem', padding: '0.75rem 1rem', background: '#4a492b',
          border: '2px solid #b89446', borderRadius: '12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center'
        }}>
          <span style={{ color: '#fcfaf6', fontWeight: 700, fontSize: '0.9rem' }}>
            {lang === 'kn' ? 'ಲೈವ್ ಧ್ವನಿ ಕರೆ ಚಾಲನೆಯಲ್ಲಿದೆ — ಮಾತನಾಡಿ...' : 'Live Voice Call Active — Speak naturally in Kannada, English, or Hindi'}
            {recording ? ' [Listening]' : (speakingIdx !== null ? ' [Speaking]' : '')}
          </span>
          <button
            onClick={toggleVoiceCallMode}
            style={{ background: '#991b1b', color: '#fff', border: '1px solid #fcfaf6', borderRadius: '8px', padding: '5px 12px', cursor: 'pointer', fontWeight: 700 }}
          >
            {lang === 'kn' ? 'ಕರೆ ಮುಗಿಸಿ' : 'End Call'}
          </button>
        </div>
      )}

      {/* Conversation Box */}
      <div style={{
        background: '#fcfaf6',
        border: '1.5px solid #242314',
        borderRadius: '16px',
        padding: '1.25rem',
        minHeight: '380px',
        maxHeight: '560px',
        overflowY: 'auto',
        display: 'flex',
        flexDirection: 'column',
        gap: '12px',
        boxShadow: '0 8px 28px rgba(36, 35, 20, 0.12), inset 0 0 0 1px rgba(184, 148, 70, 0.25)'
      }}>
        {messages.map((m, idx) => (
          <div
            key={m.id || idx}
            style={{
              alignSelf: m.sender === 'user' ? 'flex-end' : 'flex-start',
              maxWidth: '86%',
              background: m.sender === 'user' ? '#4a492b' : '#f2e8da',
              border: m.sender === 'user' ? '1.5px solid #b89446' : '1.5px solid #242314',
              borderRadius: '12px',
              padding: '12px 14px',
              color: m.sender === 'user' ? '#fcfaf6' : '#242314',
              fontSize: '0.92rem',
              lineHeight: 1.5
            }}
          >
            {m.previewUrl && (
              <img
                src={m.previewUrl}
                alt="Uploaded sample"
                style={{ width: '100%', maxHeight: '210px', objectFit: 'cover', borderRadius: '8px', marginBottom: '8px', border: '1px solid #b89446' }}
              />
            )}

            {m.sender === 'bot' && (m.confidencePct > 0 || m.imageRequestId) && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '6px' }}>
                {m.confidencePct > 0 && (
                  <span style={{ fontSize: '0.72rem', fontWeight: 700, background: '#4a492b', color: '#fcfaf6', border: '1px solid #b89446', padding: '2px 8px', borderRadius: '10px' }}>
                    Confidence: {m.confidencePct}%
                  </span>
                )}
                {m.imageRequestId && (
                  <span style={{ fontSize: '0.7rem', color: '#242314', background: '#e6d9c9', padding: '2px 7px', borderRadius: '10px', border: '1px solid #242314' }}>
                    ID: {m.imageRequestId.slice(0, 8)}
                  </span>
                )}
              </div>
            )}

            {renderMessageContent(m.text, m.sender)}

            {m.sources && m.sources.length > 0 && (
              <div style={{ marginTop: '8px', fontSize: '0.74rem', color: '#6e6552', borderTop: '1px dashed #b89446', paddingTop: '5px' }}>
                Sources: {m.sources.join(' · ')}
              </div>
            )}

            {m.retryPayload && (
              <button
                onClick={() => {
                  const p = m.retryPayload;
                  if (p.type === 'feature') executeFeatureRequest(p.featureId, p.file, p.customMsg, p.imgReqId);
                  else handleSend(p.text);
                }}
                style={{ marginTop: '8px', background: '#92400e', color: '#fff', border: '1px solid #242314', borderRadius: '6px', padding: '4px 10px', fontSize: '0.78rem', cursor: 'pointer' }}
              >
                Retry
              </button>
            )}

            {m.sender === 'bot' && (
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: '8px', borderTop: '1px solid rgba(36, 35, 20, 0.2)', paddingTop: '6px' }}>
                <button
                  onClick={() => speakText(m.text, idx)}
                  style={{ background: 'none', border: 'none', color: '#4a492b', fontWeight: 700, cursor: 'pointer', fontSize: '0.78rem' }}
                >
                  {speakingIdx === idx ? 'Stop / ನಿಲ್ಲಿಸಿ' : 'Listen / ಕೇಳಿ'}
                </button>
                <span style={{ fontSize: '0.7rem', color: '#6e6552' }}>{m.time}</span>
              </div>
            )}

            {m.chips && m.chips.length > 0 && (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginTop: '8px' }}>
                {m.chips.map((chip, cIdx) => (
                  <button
                    key={cIdx}
                    onClick={() => handleSend(chip)}
                    style={{
                      background: '#fcfaf6', border: '1.5px solid #242314',
                      color: '#242314', fontWeight: 600, borderRadius: '14px', padding: '3px 10px', fontSize: '0.75rem', cursor: 'pointer'
                    }}
                  >
                    {chip}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div style={{ alignSelf: 'flex-start', background: '#efe7dc', border: '1.5px solid #b89446', padding: '10px 14px', borderRadius: '12px', color: '#4a492b', fontWeight: 600, fontSize: '0.85rem' }}>
            {lang === 'kn' ? 'ರೈತಣ್ಣ ಕೃಷಿ AI ವಿಶ್ಲೇಷಿಸುತ್ತಿದೆ...' : 'Analysing independently with Raitanna AI modules...'}
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div style={{
        marginTop: '1rem', display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap',
        background: '#fcfaf6', border: '2px solid #242314',
        borderRadius: '18px', padding: '8px 12px', boxShadow: '0 4px 18px rgba(36, 35, 20, 0.14), inset 0 0 0 1px rgba(184, 148, 70, 0.35)'
      }}>
        <button
          onClick={() => { setActiveFeature('identify_plant'); fileInputRef.current?.click(); }}
          title="Upload Plant / Leaf / Pest Photo"
          style={{ background: '#efe7dc', border: '1px solid #242314', color: '#242314', borderRadius: '8px', fontSize: '0.76rem', fontWeight: 700, cursor: 'pointer', padding: '5px 9px' }}
        >
          Photo
        </button>
        <button
          onClick={() => setShowSoilModal(true)}
          title="Soil Photo, PDF Report & Lab Values"
          style={{ background: '#efe7dc', border: '1px solid #242314', color: '#242314', borderRadius: '8px', fontSize: '0.76rem', fontWeight: 700, cursor: 'pointer', padding: '5px 9px' }}
        >
          Soil / PDF
        </button>
        <button
          onClick={toggleVoiceRecording}
          title="Single Voice Query"
          style={{ background: recording ? '#991b1b' : '#efe7dc', border: '1px solid #242314', color: recording ? '#fff' : '#242314', borderRadius: '8px', fontSize: '0.76rem', fontWeight: 700, cursor: 'pointer', padding: '5px 9px' }}
        >
          {recording ? 'Stop' : 'Mic'}
        </button>
        <button
          onClick={toggleVoiceCallMode}
          title="Two-Way Voice Call Mode"
          style={{
            background: voiceCallActive ? '#4a492b' : '#efe7dc',
            border: '1.5px solid #b89446', color: voiceCallActive ? '#fcfaf6' : '#242314', fontSize: '0.76rem',
            fontWeight: 700, cursor: 'pointer', padding: '5px 10px', borderRadius: '8px', whiteSpace: 'nowrap'
          }}
        >
          {voiceCallActive ? 'On Call' : 'Call'}
        </button>

        <input
          type="text"
          value={input}
          placeholder={greetings[lang].placeholder}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSend()}
          style={{
            flex: 1, minWidth: '140px', background: 'transparent', border: 'none',
            color: '#242314', fontSize: '0.95rem', outline: 'none', padding: '6px 4px'
          }}
        />

        <button
          onClick={() => handleSend()}
          disabled={!input.trim()}
          style={{
            background: '#4a492b', color: '#fcfaf6', border: '1.5px solid #b89446', borderRadius: '8px',
            padding: '6px 14px', cursor: 'pointer', fontWeight: 700, fontSize: '0.84rem',
            opacity: !input.trim() ? 0.5 : 1
          }}
        >
          Send
        </button>
      </div>

      <div style={{ textAlign: 'center', marginTop: '0.6rem', fontSize: '0.8rem', color: '#6e6552' }}>
        Kannada · English · Hindi · Two-Way Voice Call · Request-Scoped Vision Isolation
      </div>

      {/* Soil Analysis Modal (Photo + PDF Report + Manual Lab Values) */}
      {showSoilModal && (
        <div style={{
          position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
          background: 'rgba(36, 35, 20, 0.72)', display: 'flex', alignItems: 'center',
          justifyContent: 'center', zIndex: 1000, padding: '1rem'
        }}>
          <div style={{
            background: '#fcfaf6', border: '2px solid #242314', borderRadius: '16px',
            maxWidth: '470px', width: '100%', padding: '1.5rem', color: '#242314',
            boxShadow: '0 16px 48px rgba(36,35,20,0.35), inset 0 0 0 1px #b89446'
          }}>
            <h3 style={{ margin: '0 0 0.75rem', fontSize: '1.1rem', color: '#4a492b' }}>
              {lang === 'kn' ? 'ಮಣ್ಣು ವಿಶ್ಲೇಷಣೆ (ಫೋಟೋ / PDF / ಲ್ಯಾಬ್ ವರದಿ)' : 'Soil Photo & Soil Health Card Analysis'}
            </h3>

            <div style={{ display: 'flex', gap: '8px', marginBottom: '1rem' }}>
              <button
                onClick={() => soilDocInputRef.current?.click()}
                style={{
                  flex: 1, background: '#4a492b', border: '1.5px solid #b89446',
                  color: '#fcfaf6', padding: '9px', borderRadius: '8px', cursor: 'pointer', fontWeight: 700, fontSize: '0.84rem'
                }}
              >
                {lang === 'kn' ? 'ಮಣ್ಣು ಫೋಟೋ / PDF ಅಪ್ಲೋಡ್' : 'Upload Soil Photo or PDF Report'}
              </button>
            </div>

            <div style={{ fontSize: '0.8rem', color: '#4a492b', marginBottom: '8px', fontWeight: 700 }}>
              {lang === 'kn' ? 'ಅಥವಾ ಲ್ಯಾಬ್ ಅಂಕಿಅಂಶಗಳನ್ನು ನಮೂದಿಸಿ:' : 'Or enter Soil Health Card Lab Measurements:'}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', marginBottom: '1.15rem' }}>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>Target Crop</label>
                <select
                  value={soilForm.crop}
                  onChange={e => setSoilForm({ ...soilForm, crop: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                >
                  {['maize', 'rice', 'tomato', 'chilli', 'okra', 'cotton', 'ragi', 'sugarcane', 'groundnut', 'wheat', 'arecanut', 'coconut'].map(c => (
                    <option key={c} value={c}>{c.toUpperCase()}</option>
                  ))}
                </select>
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>pH (4.0 - 9.5)</label>
                <input
                  type="number" step="0.1" value={soilForm.ph}
                  onChange={e => setSoilForm({ ...soilForm, ph: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>Organic Carbon (%)</label>
                <input
                  type="number" step="0.05" value={soilForm.oc}
                  onChange={e => setSoilForm({ ...soilForm, oc: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>Nitrogen N (kg/ha)</label>
                <input
                  type="number" value={soilForm.n}
                  onChange={e => setSoilForm({ ...soilForm, n: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>Phosphorus P (kg/ha)</label>
                <input
                  type="number" value={soilForm.p}
                  onChange={e => setSoilForm({ ...soilForm, p: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', color: '#4a492b', fontWeight: 600 }}>Potassium K (kg/ha)</label>
                <input
                  type="number" value={soilForm.k}
                  onChange={e => setSoilForm({ ...soilForm, k: e.target.value })}
                  style={{ width: '100%', padding: '6px', background: '#ffffff', border: '1.5px solid #242314', color: '#242314', borderRadius: '6px' }}
                />
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
              <button
                onClick={() => setShowSoilModal(false)}
                style={{ background: '#efe7dc', border: '1.5px solid #242314', color: '#242314', padding: '6px 14px', borderRadius: '6px', cursor: 'pointer', fontWeight: 600 }}
              >
                Cancel
              </button>
              <button
                onClick={handleSoilSubmit}
                style={{ background: '#4a492b', border: '1.5px solid #b89446', color: '#fcfaf6', padding: '6px 16px', borderRadius: '6px', fontWeight: 'bold', cursor: 'pointer' }}
              >
                {lang === 'kn' ? 'ವರದಿ ವಿಶ್ಲೇಷಿಸಿ' : 'Analyze Lab Values'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
