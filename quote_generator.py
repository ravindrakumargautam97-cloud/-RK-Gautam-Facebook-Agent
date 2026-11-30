
import random
import hashlib
from datetime import datetime
from zoneinfo import ZoneInfo


# ==========================================
# RK GAUTAM GROWTH QUOTE GENERATOR V2
# ==========================================

PAGE_NAME = "RK Gautam Digital World"

PHOTO_CONTENT = {
    "morning": {
        "title": "GOOD MORNING",
        "lines": [
            "नई सुबह, नई उम्मीद।",
            "आज खुद के लिए कुछ अच्छा करो।",
            "हर सुबह एक नया अवसर है।",
            "मुस्कान से दिन की शुरुआत करो।",
            "आज की मेहनत कल की सफलता है।",
            "अपने सपनों को एक और मौका दो।",
        ],
        "tags": [
            "#GoodMorning",
            "#MorningMotivation",
            "#PositiveLife",
        ],
    },

    "afternoon": {
        "title": "KEEP GOING",
        "lines": [
            "थक जाना ठीक है, हार मानना नहीं।",
            "छोटी कोशिश भी बदलाव लाती है।",
            "समय की कीमत समझो।",
            "अपने लक्ष्य को मत भूलो।",
            "मेहनत आज करो, परिणाम कल मिलेगा।",
            "खुद की प्रगति पर ध्यान दो।",
        ],
        "tags": [
            "#DailyMotivation",
            "#HardWork",
            "#SuccessMindset",
        ],
    },

    "evening": {
        "title": "GOOD EVENING",
        "lines": [
            "शाम का सुकून भी जरूरी है।",
            "आज की मेहनत पर गर्व करो।",
            "कुछ समय अपने लिए निकालो।",
            "हर दिन कुछ नया सिखाता है।",
            "ढलता सूरज नई सुबह का वादा है।",
            "खुशियाँ छोटी बातों में मिलती हैं।",
        ],
        "tags": [
            "#GoodEvening",
            "#EveningVibes",
            "#PeacefulLife",
        ],
    },

    "night": {
        "title": "GOOD NIGHT",
        "lines": [
            "आज की चिंता आज ही छोड़ दो।",
            "कल फिर एक नया अवसर मिलेगा।",
            "सुकून से सोना भी एक खुशी है।",
            "अपने सपनों पर विश्वास रखो।",
            "आज आराम करो, कल फिर मेहनत करो।",
            "हर अंधेरी रात के बाद सुबह आती है।",
        ],
        "tags": [
            "#GoodNight",
            "#SweetDreams",
            "#PeacefulNight",
        ],
    },
}


# ==========================================
# ORIGINAL REEL SCRIPTS
# ==========================================

REEL_CONTENT = {
    "morning": {
        "title": "MORNING MOTIVATION",

        "hooks": [
            "अगर जिंदगी बदलनी है, तो यह बात याद रखना।",
            "सफलता का इंतजार मत करो, शुरुआत करो।",
            "क्या आप भी अपने सपनों के लिए मेहनत कर रहे हैं?",
            "आज की यह छोटी सी बात आपके काम आ सकती है।",
        ],

        "stories": [
            [
                "एक इंसान रोज अपने सपनों के लिए थोड़ा समय निकालता था, भले ही उसके पास बहुत कम साधन थे।",
                "लोग उसकी छोटी कोशिशों पर हंसते थे, लेकिन उसने सीखना और मेहनत करना कभी नहीं छोड़ा।",
                "समय के साथ उसकी मेहनत ने उसे पहले से बेहतर बना दिया। आप भी आज एक छोटा कदम जरूर उठाइए।",
            ],
            [
                "हम अक्सर सही समय का इंतजार करते रहते हैं और इसी इंतजार में कई अवसर निकल जाते हैं।",
                "सफल होने के लिए हर चीज का सही होना जरूरी नहीं है। जरूरी है कि आप शुरुआत करें और अपनी गलतियों से सीखें।",
                "आज अपने लक्ष्य के लिए थोड़ा समय निकालिए। आपकी छोटी कोशिश ही आगे बढ़ने की शुरुआत बन सकती है।",
            ],
        ],

        "tags": [
            "#HindiMotivation",
            "#SuccessMindset",
            "#MotivationalStory",
        ],
    },

    "afternoon": {
        "title": "DAILY LIFE COMEDY",

        "hooks": [
            "नौकरी करने वालों की जिंदगी भी कमाल है।",
            "सैलरी आने की खुशी कितनी देर रहती है?",
            "ऑफिस जाने वालों को यह बात जरूर समझ आएगी।",
            "मिडिल क्लास की जिंदगी का असली कॉमेडी शो।",
        ],

        "stories": [
            [
                "सैलरी आने से पहले हम सोचते हैं कि इस महीने बहुत सारी बचत करेंगे और अपने लिए कुछ नया खरीदेंगे।",
                "फिर किराया, बिजली का बिल, मोबाइल रिचार्ज और ईएमआई एक साथ दरवाजे पर आ जाते हैं।",
                "आखिर में बैंक बैलेंस देखकर लगता है कि सैलरी हमारे खाते में सिर्फ नमस्ते करने आई थी।",
            ],
            [
                "सुबह अलार्म बजता है तो हम कहते हैं बस पांच मिनट और सो लेते हैं। फिर अचानक आधा घंटा निकल जाता है।",
                "ऑफिस पहुंचकर सोचते हैं कि आज जल्दी घर जाएंगे, लेकिन शाम होते ही नया काम मिल जाता है।",
                "घर पहुंचकर अगले दिन जल्दी उठने का वादा करते हैं। और फिर वही कहानी दोबारा शुरू हो जाती है।",
            ],
        ],

        "tags": [
            "#HindiComedy",
            "#OfficeLife",
            "#MiddleClassLife",
        ],
    },

    "evening": {
        "title": "EVENING MOTIVATION",

        "hooks": [
            "जिंदगी की यह सीख हमेशा याद रखना।",
            "हर इंसान की जिंदगी में मुश्किल समय आता है।",
            "क्या आप अपनी जिंदगी से खुश हैं?",
            "कभी खुद के लिए भी समय निकालकर देखिए।",
        ],

        "stories": [
            [
                "हम दिन भर काम करते हैं, जिम्मेदारियां निभाते हैं और दूसरों की जरूरतों का ध्यान रखते हैं।",
                "लेकिन इस भागदौड़ में कई बार अपने लिए समय निकालना भूल जाते हैं। जिंदगी केवल काम करने का नाम नहीं है।",
                "कुछ समय परिवार के साथ बिताइए, प्रकृति को देखिए और अपनी छोटी खुशियों की कद्र करना सीखिए।",
            ],
            [
                "हर शाम हमें याद दिलाती है कि चाहे दिन कितना भी मुश्किल रहा हो, वह हमेशा नहीं रहता।",
                "आज अगर कोई काम पूरा नहीं हुआ तो उससे सीखिए। खुद को दूसरों से कम समझने की जरूरत नहीं है।",
                "अपनी मेहनत की कद्र कीजिए और कल एक नई ऊर्जा के साथ फिर कोशिश करने के लिए तैयार रहिए।",
            ],
        ],

        "tags": [
            "#LifeLessons",
            "#PositiveThinking",
            "#HindiMotivation",
        ],
    },

    "night": {
        "title": "PEACEFUL NIGHT",

        "hooks": [
            "सोने से पहले यह बात जरूर याद रखना।",
            "कुछ बातें दिल को सुकून देती हैं।",
            "जिंदगी में अपने लोगों की कद्र करना सीखिए।",
            "आज का दिन कैसा भी रहा हो, यह बात सुनिए।",
        ],

        "stories": [
            [
                "जिंदगी में पैसा कमाना जरूरी है, लेकिन अपने परिवार और रिश्तों के लिए समय निकालना भी उतना ही जरूरी है।",
                "कई बार हम बड़ी खुशियों की तलाश में अपने आसपास मौजूद छोटी खुशियों को देखना भूल जाते हैं।",
                "आज रात उन लोगों को याद कीजिए जो आपका साथ देते हैं। उनके लिए अपने दिल में प्यार और सम्मान बनाए रखिए।",
            ],
            [
                "अगर आज आपका दिन अच्छा नहीं रहा तो खुद को दोष देने के बजाय अपने अनुभव से कुछ नया सीखने की कोशिश कीजिए।",
                "हर दिन हमारी उम्मीद के अनुसार नहीं होता, लेकिन हर नया दिन हमें फिर से कोशिश करने का अवसर देता है।",
                "आज अपने मन को आराम दीजिए और कल की शुरुआत एक नई उम्मीद और सकारात्मक सोच के साथ कीजिए।",
            ],
        ],

        "tags": [
            "#EmotionalStory",
            "#LifeQuotes",
            "#GoodNight",
        ],
    },
}


FOLLOW_CTA = [
    "ऐसी और वीडियो के लिए हमारा पेज फॉलो करें।",
    "रोज नई कहानियों के लिए हमें फॉलो करें।",
    "ऐसी ही अच्छी बातों के लिए पेज फॉलो करें।",
    "नई वीडियो देखने के लिए हमारे साथ जुड़े रहें।",
]


QUESTIONS = [
    "आपकी इस बारे में क्या राय है?",
    "आज आपका दिन कैसा रहा?",
    "क्या आपने भी ऐसा अनुभव किया है?",
]


# ==========================================
# GENERATE GROWTH CONTENT
# ==========================================

def generate_quote(
    theme,
    media_type="photo",
    used_quotes=None
):

    if theme not in PHOTO_CONTENT:
        raise ValueError("Invalid theme")

    if media_type not in ("photo", "reel"):
        raise ValueError("Invalid media type")

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date().isoformat()

    seed = hashlib.sha256(
        f"{today}-{theme}-{media_type}".encode()
    ).hexdigest()

    rng = random.Random(seed)

    used_quotes = set(used_quotes or [])

    for attempt in range(200):

        if media_type == "photo":

            data = PHOTO_CONTENT[theme]

            title = data["title"]

            lines = rng.sample(
                data["lines"], 2
            )

        else:

            data = REEL_CONTENT[theme]

            title = data["title"]

            hook = rng.choice(data["hooks"])

            story = rng.choice(data["stories"])

            cta = rng.choice(FOLLOW_CTA)

            lines = [
                hook,
                *story,
                cta
            ]

        quote_id = hashlib.sha256(
            "\n".join(lines).encode("utf-8")
        ).hexdigest()

        if quote_id not in used_quotes:
            break

    else:
        raise RuntimeError(
            "No unused content found. "
            "Add more original scripts."
        )

    hashtags = data["tags"].copy()

    hashtags += [
        "#RKGautam",
        "#RKDigitalWorld",
    ]

    if media_type == "reel":
        hashtags.append("#FacebookReels")

    english = (
        "Follow for more original content."
    )

    caption = (
        title
        + "\n\n"
        + "\n".join(lines)
        + "\n\n"
        + rng.choice(QUESTIONS)
        + "\n\n"
        + f"Follow: {PAGE_NAME}"
        + "\n\n"
        + " ".join(hashtags)
    )

    return {
        "id": quote_id,
        "title": title,
        "theme": theme,
        "lines": lines,
        "english": english,
        "caption": caption,
        "hashtags": hashtags,
    }


# ==========================================
# TEST ALL 8 CONTENT TYPES
# ==========================================

if __name__ == "__main__":

    used = set()

    for theme in PHOTO_CONTENT:

        for media_type in ("photo", "reel"):

            result = generate_quote(
                theme,
                media_type,
                used
            )

            used.add(result["id"])

            print("=" * 45)
            print("Theme:", theme)
            print("Type:", media_type)
            print(result["caption"])

    print("=" * 45)
    print("ALL 8 GROWTH CONTENT TESTS PASSED")
