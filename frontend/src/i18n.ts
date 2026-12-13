export type Lang = "te" | "hi" | "en";

export const LANG_NAME: Record<Lang, string> = { te: "తెలుగు", hi: "हिन्दी", en: "English" };
export const locale = (lang: Lang) => ({ te: "te-IN", hi: "hi-IN", en: "en-IN" })[lang];

// Every on-screen word in Telugu and Hindi, with an English line underneath for judges and helpers.
const ui = {
  appName: { te: "బోలో సర్కార్", hi: "बोलो सरकार", en: "Bolo-Sarkar" },
  tagline: { te: "మాట్లాడితే చాలు, మీ పెన్షన్ సమస్యకు దారి చూపిస్తాం", hi: "बस बोलिए, आपकी पेंशन की समस्या का रास्ता बताएँगे", en: "Just speak: we show you the way to fix your pension problem" },
  start: { te: "మాట్లాడటం మొదలుపెట్టండి", hi: "बोलना शुरू करें", en: "Start talking" },
  startHint: { te: "మైక్ బటన్ నొక్కండి. తర్వాత మామూలుగా మాట్లాడండి, ఏమీ నొక్కనవసరం లేదు.", hi: "माइक बटन दबाइए। फिर आराम से बोलिए, कुछ और दबाने की ज़रूरत नहीं।", en: "Tap the mic once. Then just talk: no more buttons needed." },
  listening: { te: "వింటున్నాను… మాట్లాడండి", hi: "सुन रहा हूँ… बोलिए", en: "Listening… speak now" },
  hearing: { te: "వింటున్నాను…", hi: "सुन रहा हूँ…", en: "Hearing you…" },
  thinking: { te: "అర్థం చేసుకుంటున్నాను…", hi: "समझ रहा हूँ…", en: "Understanding…" },
  speaking: { te: "మాట్లాడుతున్నాను… మధ్యలో మాట్లాడవచ్చు", hi: "बोल रहा हूँ… बीच में बोल सकते हैं", en: "Speaking… you can interrupt" },
  connecting: { te: "సిద్ధమవుతోంది…", hi: "तैयार हो रहा है…", en: "Getting ready…" },
  demo: { te: "డెమో చూడండి", hi: "डेमो देखें", en: "Play demo case" },
  demoRunning: { te: "డెమో నడుస్తోంది", hi: "डेमो चल रहा है", en: "Demo running" },
  stop: { te: "ఆపండి", hi: "रोकें", en: "Stop" },
  repeat: { te: "మళ్ళీ చెప్పండి", hi: "फिर से बोलें", en: "Repeat" },
  restart: { te: "మొదటి నుంచి", hi: "शुरू से", en: "Start over" },
  heard: { te: "మీరు చెప్పింది", hi: "आपने कहा", en: "You said" },
  typeInstead: { te: "టైప్ చేయండి", hi: "टाइप करें", en: "Type instead" },
  send: { te: "పంపండి", hi: "भेजें", en: "Send" },
  understood: { te: "అర్థమైనవి", hi: "समझी गई बातें", en: "What I understood" },
  reason: { te: "కారణం", hi: "कारण", en: "Why your pension is stuck" },
  whatToSay: { te: "సచివాలయంలో ఇలా చెప్పండి", hi: "सचिवालय में ऐसे कहिए", en: "Say this at the secretariat" },
  bring: { te: "ఈ పత్రాలు తీసుకెళ్ళండి", hi: "ये कागज़ ले जाइए", en: "Documents to carry" },
  letter: { te: "దరఖాస్తు లేఖ", hi: "आवेदन पत्र", en: "Request letter" },
  complaint: { te: "ఫిర్యాదు లేఖ (15 రోజుల తర్వాత)", hi: "शिकायत पत्र (15 दिन बाद)", en: "Complaint (after 15 days)" },
  newCase: { te: "కొత్త సమస్య", hi: "नई समस्या", en: "New problem" },
  print: { te: "ప్రింట్ / PDF", hi: "प्रिंट / PDF", en: "Print / save PDF" },
  back: { te: "వెనక్కి", hi: "वापस", en: "Back" },
  conversations: { te: "సంభాషణలు", hi: "बातचीत", en: "Conversations" },
  likely: { te: "ఎక్కువగా ఇదే కారణం (మీకు తెలియని విషయం ఒకటి ఉంది, ముందు సచివాలయంలో చెక్ చేయించండి)", hi: "सबसे संभावित कारण (एक बात आपको पता नहीं थी, पहले सचिवालय में जाँच करवाइए)", en: "Most likely reason (one answer was \"don't know\": get it checked at the secretariat first)" },
  alsoCheck: { te: "ఇది కూడా చెక్ చేయించండి", hi: "यह भी जाँच करवाइए", en: "Also check" },
  caseId: { te: "కేసు నంబర్", hi: "केस नंबर", en: "Case number" },
  caseNote: {
    te: "ఈ నంబర్ ఈ సహాయ కేంద్రం కోసం మాత్రమే. ఇది ప్రభుత్వానికి పంపబడదు: లేఖను మీరే సచివాలయంలో ఇవ్వాలి.",
    hi: "यह नंबर सिर्फ़ इस सहायता केंद्र के लिए है। यह सरकार को नहीं भेजा जाता: पत्र आपको खुद सचिवालय में देना है।",
    en: "This number is for this help centre only. It is not sent to the government: hand in the letter at the secretariat yourself.",
  },
  pinNeeded: { te: "ఈ పేజీ సిబ్బంది కోసం. పిన్ కావాలి.", hi: "यह पेज स्टाफ के लिए है। पिन चाहिए।", en: "This page is for staff. A PIN is needed." },
  enterPin: { te: "పిన్ ఇవ్వండి", hi: "पिन डालें", en: "Enter PIN" },
  followUp: { te: "ఈ తేదీన మళ్ళీ చెక్ చేయండి", hi: "इस तारीख को फिर जाँचें", en: "Check again on" },
  officer: { te: "అధికారి పేజీ", hi: "अधिकारी पेज", en: "Officer view" },
  officerTitle: { te: "పెన్షన్లు ఎందుకు ఆగిపోయాయి: ఈ కేంద్రం సారాంశం", hi: "पेंशन क्यों रुकी हैं: इस केंद्र का सारांश", en: "Why pensions are stuck here: summary for officials" },
  sampleData: { te: "నమూనా డేటా", hi: "नमूना डेटा", en: "Sample data, not real cases" },
  casesTotal: { te: "మొత్తం కేసులు", hi: "कुल केस", en: "Total cases" },
  casesOpen: { te: "పెండింగ్", hi: "बाकी", en: "Open" },
  casesResolved: { te: "పరిష్కారమైనవి", hi: "हल हुए", en: "Resolved" },
  followUpsDue: { te: "ఫాలో-అప్ చేయాల్సినవి", hi: "फॉलो-अप बाकी", en: "Follow-ups due" },
  insightTail: { te: "", hi: "", en: "Fixing this one problem in a single drive would help the most people." },
  whyStuck: { te: "పెన్షన్ ఆగిపోవడానికి కారణాలు", hi: "पेंशन रुकने के कारण", en: "Why pensions are stuck" },
  noCases: { te: "ఇంకా కేసులు లేవు", hi: "अभी कोई केस नहीं", en: "No cases yet" },
  byArea: { te: "ప్రాంతాల వారీగా", hi: "इलाके के अनुसार", en: "By area" },
  area: { te: "ప్రాంతం", hi: "इलाका", en: "Area" },
  topReason: { te: "ముఖ్య కారణం", hi: "मुख्य कारण", en: "Top reason" },
  noneDue: { te: "ఇప్పుడు ఫాలో-అప్ అవసరం లేదు", hi: "अभी कोई फॉलो-अप बाकी नहीं", en: "No follow-ups due now" },
  markResolved: { te: "పరిష్కారమైంది", hi: "हल हो गया", en: "Resolved" },
  recentCases: { te: "ఇటీవలి కేసులు", hi: "हाल के केस", en: "Recent cases" },
  status: { te: "స్థితి", hi: "स्थिति", en: "Status" },
  downloadCsv: { te: "CSV డౌన్‌లోడ్", hi: "CSV डाउनलोड", en: "Download CSV" },
  addSample: { te: "నమూనా డేటా చూపించు", hi: "नमूना डेटा दिखाएँ", en: "Show sample data" },
  removeSample: { te: "నమూనా డేటా తీసివేయి", hi: "नमूना डेटा हटाएँ", en: "Remove sample data" },
  officerPrivacy: { te: "పేర్లు, ఆధార్, బ్యాంక్ లేదా ఫోన్ నంబర్లు ఇక్కడ నిల్వ చేయబడవు.", hi: "नाम, आधार, बैंक या फ़ोन नंबर यहाँ सेव नहीं होते।", en: "No names, Aadhaar, bank or phone numbers are stored here." },
  replyTime: { te: "జవాబు సమయం", hi: "जवाब का समय", en: "Reply time" },
  micBlocked: { te: "మైక్ అనుమతి లేదు. బ్రౌజర్‌లో మైక్‌ని అనుమతించండి.", hi: "माइक की अनुमति नहीं है। ब्राउज़र में माइक की अनुमति दीजिए।", en: "Microphone is blocked. Allow the microphone in your browser." },
  silentMic: { te: "మైక్ నుంచి శబ్దం రావడం లేదు. కంప్యూటర్‌లో మైక్ వాల్యూమ్ సున్నాలో ఉందేమో లేదా మ్యూట్ అయిందేమో చూడండి (సెట్టింగ్స్ → సౌండ్ → ఇన్‌పుట్).", hi: "माइक से कोई आवाज़ नहीं आ रही। कंप्यूटर में माइक का वॉल्यूम शून्य या म्यूट तो नहीं, देखिए (सेटिंग्स → साउंड → इनपुट)।", en: "No sound is coming from the microphone. Its volume may be zero or muted: check Settings → Sound → Input." },
  offline: { te: "సర్వర్‌తో కనెక్షన్ పోయింది. మళ్ళీ ప్రయత్నిస్తోంది…", hi: "सर्वर से कनेक्शन टूटा। फिर कोशिश हो रही है…", en: "Lost connection to the server. Retrying…" },
  privacy: { te: "మీ మాటలు ఈ కంప్యూటర్‌లోనే ఉంటాయి. ఇంటర్నెట్‌కి పంపబడవు.", hi: "आपकी बातें इसी कंप्यूटर पर रहती हैं। इंटरनेट पर नहीं भेजी जातीं।", en: "Your voice stays on this computer. Nothing is sent to the internet." },
  name: { te: "పేరు", hi: "नाम", en: "Name" },
  village: { te: "గ్రామం / వార్డు", hi: "गांव / वार्ड", en: "Village / ward" },
  aadhaar: { te: "ఆధార్ చివరి 4 అంకెలు", hi: "आधार के आखिरी 4 अंक", en: "Aadhaar last 4 digits" },
  phone: { te: "ఫోన్", hi: "फ़ोन", en: "Phone" },
  date: { te: "తేదీ", hi: "तारीख", en: "Date" },
  signature: { te: "సంతకం / వేలిముద్ర", hi: "हस्ताक्षर / अंगूठा", en: "Signature / thumb impression" },
  subject: { te: "విషయం", hi: "विषय", en: "Subject" },
  respected: { te: "గౌరవనీయులైన", hi: "आदरणीय", en: "Respected Sir / Madam," },
  yoursFaithfully: { te: "భవదీయులు", hi: "भवदीय", en: "Yours faithfully" },
  showEnglish: { te: "ఇంగ్లీష్‌లో చూపించు", hi: "अंग्रेज़ी में दिखाएँ", en: "Show in English" },
  showNative: { te: "తెలుగులో చూపించు", hi: "हिंदी में दिखाएँ", en: "Show in my language" },
  noConversations: { te: "ఇంకా సంభాషణలు లేవు", hi: "अभी कोई बातचीत नहीं", en: "No conversations yet" },
  brandSub: { te: "ఎన్టీఆర్ భరోసా పెన్షన్ సహాయం", hi: "एनटीआर भरोसा पेंशन सहायता", en: "NTR Bharosa pension help" },
  heardBy: { te: "యంత్రం విన్నది:", hi: "मशीन ने सुना:", en: "Speech recognition heard:" },
  demoTag: { te: "డెమో", hi: "डेमो", en: "demo" },
  notFinished: { te: "పూర్తి కాలేదు", hi: "पूरी नहीं हुई", en: "Not finished" },
  turns: { te: "మాటలు", hi: "बातें", en: "turns" },
  storedNote: { te: "ప్రతి సంభాషణ ఈ కంప్యూటర్‌లోనే ఉంటుంది, జవాబు సమయంతో సహా. పేర్లు, పెద్ద నంబర్లు దాచబడతాయి; కొన్ని రోజుల తర్వాత సంభాషణలు తొలగించబడతాయి.", hi: "हर बातचीत इसी कंप्यूटर पर रहती है, जवाब के समय के साथ। नाम और लंबे नंबर छिपाए जाते हैं; कुछ दिनों बाद बातचीत मिटा दी जाती है।", en: "Every turn is stored on this computer with its reply time. Names and long numbers are hidden; conversations are deleted after a set number of days (KEEP_DAYS, default 30)." },
  person: { te: "వ్యక్తి", hi: "व्यक्ति", en: "Person" },
  sttTime: { te: "వినడానికి", hi: "सुनने में", en: "speech to text" },
  serverTime: { te: "మొత్తం", hi: "कुल", en: "server" },
  englishToggle: { te: "ఇంగ్లీష్ ఉపశీర్షికలు", hi: "अंग्रेज़ी उपशीर्षक", en: "English captions" },
  ms: { te: "మి.సె.", hi: "मि.से.", en: "ms" },
  seconds: { te: "సె.", hi: "से.", en: "s" },
  typing: { te: "జవాబు టైప్ చేసి పంపండి", hi: "जवाब लिखकर भेजिए", en: "Type your answer and send" },
  question: { te: "ప్రశ్న", hi: "सवाल", en: "Question" },
  showConversation: { te: "పూర్తి సంభాషణ చూపించు", hi: "पूरी बातचीत दिखाएँ", en: "Show the full conversation" },
  whyLong: { te: "ఎందుకు? పూర్తి వివరణ", hi: "क्यों? पूरी जानकारी", en: "Why? Full explanation" },
  whatToDo: { te: "మీరు చేయాల్సింది", hi: "आपको क्या करना है", en: "What to do" },
  switchTitle: { te: "భాష మార్చాలా?", hi: "भाषा बदलें?", en: "Change language?" },
  switchBody: { te: "భాష మారిస్తే కొత్త సంభాషణ మొదలవుతుంది. ఇప్పటి జవాబు, లేఖ తెర మీద నుంచి పోతాయి.", hi: "भाषा बदलने पर नई बातचीत शुरू होगी। अभी का जवाब और पत्र स्क्रीन से हट जाएँगे।", en: "Changing the language starts a new conversation. The current answer and letter will be cleared from the screen." },
  yesSwitch: { te: "అవును, మార్చండి", hi: "हाँ, बदलें", en: "Yes, change" },
  noStay: { te: "వద్దు", hi: "नहीं", en: "No, keep this" },
  fillByVoice: { te: "మాట్లాడి వివరాలు నింపండి", hi: "बोलकर जानकारी भरें", en: "Fill details by voice" },
  clearDetails: { te: "వివరాలు తీసేయండి", hi: "जानकारी मिटाएँ", en: "Clear details" },
  fillHint: { te: "పేరు, ఊరు, ఆధార్ చివరి 4 అంకెలు, ఫోన్: మాట్లాడి లేదా టైప్ చేసి నింపండి. ఖాళీగా వదిలితే, ప్రింట్ తర్వాత చేతితో రాయవచ్చు.", hi: "नाम, गांव, आधार के आखिरी 4 अंक, फ़ोन: बोलकर या टाइप करके भरें। खाली छोड़ें तो प्रिंट के बाद हाथ से लिख सकते हैं।", en: "Name, village, Aadhaar last 4 digits, phone: fill them by speaking or typing. Leave a box empty to write it by hand after printing." },
  isRight: { te: "ఇది సరైనదేనా?", hi: "क्या यह सही है?", en: "Is this right?" },
  correct: { te: "సరైనదే", hi: "सही है", en: "Correct" },
  sayAgain: { te: "మళ్ళీ చెప్తాను", hi: "फिर से बोलूँ", en: "Say again" },
  speakField: { te: "మాట్లాడండి", hi: "बोलिए", en: "Speak" },
  notHeardField: { te: "వినిపించలేదు. మళ్ళీ ప్రయత్నించండి, లేదా టైప్ చేయండి.", hi: "सुनाई नहीं दिया। फिर कोशिश करें, या टाइप करें।", en: "Didn't catch that. Try again, or type it." },
  checkDigits: { te: "అంకెలు పూర్తిగా లేవు, ఒకసారి సరిచూడండి", hi: "अंक पूरे नहीं हैं, एक बार जाँच लें", en: "The digits look incomplete, please check" },
  detailsPrivate: { te: "ఈ వివరాలు ఈ బ్రౌజర్‌లోనే ఉంటాయి. ఎక్కడా సేవ్ కావు.", hi: "ये जानकारी इसी ब्राउज़र में रहती है। कहीं सेव नहीं होती।", en: "These details stay in this browser. They are not saved anywhere." },
  englishShort: { te: "English", hi: "English", en: "English" },
  backHome: { te: "హోమ్ పేజీకి వెనక్కి", hi: "होम पेज पर वापस", en: "Back to home" },
  howDecided: { te: "ఈ జవాబు ఎలా వచ్చింది", hi: "यह जवाब कैसे तय हुआ", en: "How I decided" },
  youSaid: { te: "మీరు చెప్పింది", hi: "आपने बताया", en: "What you told me" },
  ruleMatched: { te: "సరిపోయిన నియమం", hi: "जो नियम मिला", en: "Rule that matched" },
  because: { te: "ఎందుకంటే", hi: "क्योंकि", en: "because" },
  ruledOut: { te: "తోసిపుచ్చిన కారణాలు", hi: "जो कारण हटाए गए", en: "Reasons ruled out" },
  notNeeded: { te: "అడగాల్సిన అవసరం రాలేదు", hi: "पूछने की ज़रूरत नहीं पड़ी", en: "Not needed (a rule already matched)" },
  noRuleMatched: { te: "ఏ నియమమూ సరిపోలేదు: రాతపూర్వక కారణం అడగండి", hi: "कोई नियम नहीं मिला: लिखित कारण माँगिए", en: "No rule matched: ask for the reason in writing" },
  rulesNote: { te: "ఈ నిర్ణయం స్థిర నియమాలతో (rules.yaml) తీసుకోబడింది, AI ఊహతో కాదు.", hi: "यह फ़ैसला तय नियमों (rules.yaml) से हुआ, AI के अंदाज़े से नहीं।", en: "Decided by fixed rules (rules.yaml), not guessed by AI." },
  heardIn: { te: "మాట అర్థం చేసుకున్న సగటు సమయం", hi: "आवाज़ समझने का औसत समय", en: "Average speech-to-text time" },
  paused: { te: "ఆగాను. సిద్ధమైనప్పుడు మైక్ నొక్కండి", hi: "रुका हूँ। तैयार हों तो माइक दबाइए", en: "Paused. Tap the mic when you are ready" },
} as const;

export type Key = keyof typeof ui;
export const t = (key: Key, lang: Lang) => ui[key][lang];
export const en = (key: Key) => ui[key].en;

export const factLabels: Record<string, Record<string, { te: string; hi: string; en: string }>> = {
  pension_type: {
    widow: { te: "వితంతు పెన్షన్", hi: "विधवा पेंशन", en: "Widow pension" },
    old_age: { te: "వృద్ధాప్య పెన్షన్", hi: "वृद्धावस्था पेंशन", en: "Old-age pension" },
    disability: { te: "వికలాంగుల పెన్షన్", hi: "विकलांग पेंशन", en: "Disability pension" },
  },
  office_said: {
    mapping: { te: "ఆఫీసు: హౌస్ మ్యాపింగ్", hi: "दफ़्तर: हाउस मैपिंग", en: "Office: household mapping" },
    ekyc: { te: "ఆఫీసు: వేలిముద్ర", hi: "दफ़्तर: अंगूठा", en: "Office: fingerprint / eKYC" },
    reverification: { te: "ఆఫీసు: పరిశీలన", hi: "दफ़्तर: जांच", en: "Office: re-verification" },
    ineligible: { te: "ఆఫీసు: అర్హత లేదు", hi: "दफ़्तर: पात्र नहीं", en: "Office: not eligible" },
    none: { te: "ఆఫీసు ఏమీ చెప్పలేదు", hi: "दफ़्तर ने कुछ नहीं बताया", en: "Office gave no reason" },
  },
  eligibility_flag: {
    electricity: { te: "ఆఫీసు: కరెంట్ వాడకం", hi: "दफ़्तर: बिजली खपत", en: "Office: electricity use" },
    land: { te: "ఆఫీసు: భూమి", hi: "दफ़्तर: ज़मीन", en: "Office: land" },
    vehicle: { te: "ఆఫీసు: కారు", hi: "दफ़्तर: कार", en: "Office: car" },
    govt_job: { te: "ఆఫీసు: ప్రభుత్వ ఉద్యోగం", hi: "दफ़्तर: सरकारी नौकरी", en: "Office: government job" },
    income_tax: { te: "ఆఫీసు: ఇన్కమ్ ట్యాక్స్", hi: "दफ़्तर: इनकम टैक्स", en: "Office: income tax" },
  },
  problem: {
    stopped: { te: "ఆగిపోయింది", hi: "रुक गई", en: "Stopped" },
    never_started: { te: "ఎప్పుడూ రాలేదు", hi: "कभी नहीं मिली", en: "Never started" },
    not_credited: { te: "డబ్బులు పడటం లేదు", hi: "पैसे नहीं आ रहे", en: "Money not credited" },
  },
};

type L3 = { te: string; hi: string; en: string };

/** The label for one understood fact ("Widow pension", "Fingerprint fails"), or null if there is none. */
export function factLabel(name: string, value: string): L3 | null {
  if (factLabels[name]?.[value]) return factLabels[name][value];
  if (yesNoLabels[name] && (value === "yes" || value === "no")) return yesNoLabels[name][value];
  return null;
}
// Each yes/no fact has its own wording for both answers, so a chip never reads as a double negative.
export const yesNoLabels: Record<string, { yes: L3; no: L3 }> = {
  other_pensioner: {
    yes: { te: "ఇంట్లో ఇంకొకరికి పెన్షన్ ఉంది", hi: "घर में किसी और को पेंशन है", en: "Someone else in the household gets a pension" },
    no: { te: "ఇంట్లో ఇంకెవరికీ పెన్షన్ లేదు", hi: "घर में किसी और को पेंशन नहीं", en: "No one else in the household gets a pension" },
  },
  other_lives_with_you: {
    yes: { te: "వాళ్ళు మీతోనే ఉంటారు", hi: "वह आपके साथ रहते हैं", en: "They live with you" },
    no: { te: "వాళ్ళు వేరే ఇంట్లో ఉంటారు", hi: "वह अलग घर में रहते हैं", en: "They live in a different house" },
  },
  death_certificate: {
    yes: { te: "మరణ ధృవీకరణ పత్రం ఉంది", hi: "मृत्यु प्रमाण पत्र है", en: "Death certificate: yes" },
    no: { te: "మరణ ధృవీకరణ పత్రం లేదు", hi: "मृत्यु प्रमाण पत्र नहीं है", en: "Death certificate: no" },
  },
  aadhaar_linked: {
    yes: { te: "ఆధార్ బ్యాంకుకి లింక్ అయింది", hi: "आधार बैंक से लिंक है", en: "Aadhaar linked to bank" },
    no: { te: "ఆధార్ బ్యాంకుకి లింక్ కాలేదు", hi: "आधार बैंक से लिंक नहीं", en: "Aadhaar not linked to bank" },
  },
  fingerprint_ok: {
    yes: { te: "వేలిముద్ర పడుతుంది", hi: "अंगूठा लगता है", en: "Fingerprint works" },
    no: { te: "వేలిముద్ర పడటం లేదు", hi: "अंगूठा नहीं लगता", en: "Fingerprint fails" },
  },
  moved: {
    yes: { te: "వేరే ఊరికి మారారు", hi: "दूसरी जगह गए", en: "Moved to another place" },
    no: { te: "ఊరు మారలేదు", hi: "जगह नहीं बदली", en: "Did not move" },
  },
  sadarem_ok: {
    yes: { te: "సదరం సర్టిఫికేట్ ఉంది", hi: "सदरम प्रमाण पत्र है", en: "SADAREM certificate: yes" },
    no: { te: "సదరం సర్టిఫికేట్ లేదు", hi: "सदरम प्रमाण पत्र नहीं", en: "SADAREM certificate: no" },
  },
  age_ok: {
    yes: { te: "60 ఏళ్ళు దాటారు", hi: "60 साल से ऊपर", en: "Aged 60 or more" },
    no: { te: "60 ఏళ్ళు ఇంకా కాలేదు", hi: "अभी 60 साल नहीं", en: "Not yet 60" },
  },
};
