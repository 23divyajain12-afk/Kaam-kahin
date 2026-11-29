"""Structured API errors with Hindi / Marathi / English localization."""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse

MESSAGES: dict[str, dict[str, str]] = {
    "INVALID_MOBILE": {
        "hi": "नंबर 10 अंकों का होना चाहिए और 6-9 से शुरू होना चाहिए।",
        "mr": "मोबाईल नंबर 10 अंकी असावा आणि 6-9 ने सुरू व्हावा.",
        "en": "Mobile number must be 10 digits starting with 6-9.",
    },
    "WEAK_PASSWORD": {
        "hi": "पासवर्ड कम से कम 6 अक्षरों का होना चाहिए और आसान नहीं होना चाहिए।",
        "mr": "पासवर्ड किमान 6 अक्षरांचा असावा आणि सोपा नसावा.",
        "en": "Password must be at least 6 characters and not too common.",
    },
    "PASSWORD_EQUALS_MOBILE": {
        "hi": "पासवर्ड और मोबाइल नंबर एक जैसे नहीं हो सकते।",
        "mr": "पासवर्ड आणि मोबाईल नंबर सारखे असू शकत नाहीत.",
        "en": "Password cannot be the same as your mobile number.",
    },
    "CONSENT_REQUIRED": {
        "hi": "आगे बढ़ने के लिए नियम स्वीकार करना ज़रूरी है।",
        "mr": "पुढे जाण्यासाठी नियम मान्य करणे आवश्यक आहे.",
        "en": "You must accept the terms to continue.",
    },
    "MOBILE_ALREADY_REGISTERED": {
        "hi": "यह मोबाइल नंबर पहले से पंजीकृत है। लॉग इन करें।",
        "mr": "हा मोबाईल नंबर आधीच नोंदणीकृत आहे. लॉग इन करा.",
        "en": "This mobile number is already registered. Please log in.",
    },
    "INVALID_CREDENTIALS": {
        "hi": "मोबाइल नंबर या पासवर्ड गलत है। फिर कोशिश करें।",
        "mr": "मोबाईल नंबर किंवा पासवर्ड चुकीचा आहे. पुन्हा प्रयत्न करा.",
        "en": "Mobile number or password is wrong. Try again.",
    },
    "TOO_MANY_ATTEMPTS": {
        "hi": "बहुत बार गलत हुआ। 15 मिनट बाद फिर कोशिश करें।",
        "mr": "खूप वेळा चुकीचा प्रयत्न झाला. 15 मिनिटांनंतर पुन्हा प्रयत्न करा.",
        "en": "Too many failed attempts. Try again in 15 minutes.",
    },
    "UNAUTHORIZED": {
        "hi": "कृपया पहले लॉग इन करें।",
        "mr": "कृपया आधी लॉग इन करा.",
        "en": "Please log in first.",
    },
    "INVALID_REFRESH_TOKEN": {
        "hi": "सत्र समाप्त हो गया है। फिर से लॉग इन करें।",
        "mr": "सत्र संपले आहे. पुन्हा लॉग इन करा.",
        "en": "Session expired. Please log in again.",
    },
    "ROLE_NOT_ENABLED": {
        "hi": "यह भूमिका आपके खाते में चालू नहीं है।",
        "mr": "ही भूमिका तुमच्या खात्यात सुरू नाही.",
        "en": "This role is not enabled on your account.",
    },
    "NOT_FOUND": {
        "hi": "जानकारी नहीं मिली।",
        "mr": "माहिती सापडली नाही.",
        "en": "Not found.",
    },
    "LAST_SKILL_CANNOT_BE_REMOVED": {
        "hi": "कम से कम एक हुनर चाहिए।",
        "mr": "किमान एक कौशल्य आवश्यक आहे.",
        "en": "At least one skill is required.",
    },
    "INVALID_SKILL": {
        "hi": "अमान्य हुनर चुना गया।",
        "mr": "अवैध कौशल्य निवडले.",
        "en": "Invalid skill selected.",
    },
    "DATABASE_UNAVAILABLE": {
        "hi": "डेटाबेस अभी उपलब्ध नहीं है।",
        "mr": "डेटाबेस सध्या उपलब्ध नाही.",
        "en": "Database is currently unavailable.",
    },
    "FORBIDDEN": {
        "hi": "आपको इसकी अनुमति नहीं है।",
        "mr": "तुम्हाला याची परवानगी नाही.",
        "en": "You do not have permission for this action.",
    },
    "INVALID_JOB_STATE": {
        "hi": "इस काम की स्थिति में यह बदलाव नहीं हो सकता।",
        "mr": "या कामाच्या स्थितीत हा बदल करता येणार नाही.",
        "en": "This action is not allowed in the job's current state.",
    },
    "ALREADY_APPLIED": {
        "hi": "आप इस काम के लिए पहले ही आवेदन कर चुके हैं।",
        "mr": "तुम्ही या कामासाठी आधीच अर्ज केला आहे.",
        "en": "You have already applied for this job.",
    },
    "INVALID_APPLICATION_STATE": {
        "hi": "आवेदन की इस स्थिति में यह बदलाव नहीं हो सकता।",
        "mr": "अर्जाच्या या स्थितीत हा बदल करता येणार नाही.",
        "en": "This action is not allowed in the application's current state.",
    },
    "INVALID_TEAM_SIZE": {
        "hi": "टीम में कम से कम 2 लोग होने चाहिए।",
        "mr": "टीममध्ये किमान 2 जण असावेत.",
        "en": "A team must have at least 2 people.",
    },
    "TEAM_LEADER_MUST_HAVE_APPLIED": {
        "hi": "टीम बनाने के लिए पहले इस काम पर आवेदन करें।",
        "mr": "टीम तयार करण्यासाठी आधी या कामासाठी अर्ज करा.",
        "en": "Apply to the job before creating a team.",
    },
    "WORKER_ALREADY_HAS_TEAM": {
        "hi": "इस काम के लिए पहले से एक टीम है।",
        "mr": "या कामासाठी आधीच टीम आहे.",
        "en": "You already have a team for this job.",
    },
    "TEAM_SIZE_LIMIT": {
        "hi": "टीम तय आकार से बड़ी नहीं हो सकती।",
        "mr": "टीम ठरलेल्या आकारापेक्षा मोठी होऊ शकत नाही.",
        "en": "The team cannot exceed its target size.",
    },
    "INVITED_WORKER_MUST_HAVE_APPLIED": {
        "hi": "जिसे बुलाया जाए उसने पहले इस काम पर आवेदन किया होना चाहिए।",
        "mr": "ज्याला बोलावले आहे त्याने आधी या कामासाठी अर्ज केलेला असावा.",
        "en": "The invited worker must have applied to this job.",
    },
    "INVITATION_EXPIRED": {
        "hi": "आमंत्रण की समय सीमा खत्म हो गई है।",
        "mr": "आमंत्रणाची वेळ संपली.",
        "en": "The invitation has expired.",
    },
    "TEAM_NOT_READY": {
        "hi": "टीम में तय सभी स्वीकार नहीं हुए हैं।",
        "mr": "टीममध्ये सर्वांनी स्वीकारलेले नाही.",
        "en": "The team is not ready.",
    },
    "TEAM_NOT_SUBMITTED": {
        "hi": "टीम अभी जमा नहीं हुई है।",
        "mr": "टीम अजून सादर केलेली नाही.",
        "en": "The team has not been submitted.",
    },
    "TEAM_NOT_APPROVED": {
        "hi": "टीम को पहले मंजूरी मिलनी चाहिए।",
        "mr": "टीमला आधी मंजुरी मिळावी.",
        "en": "The team must be approved first.",
    },
    "CONTACTS_LOCKED": {
        "hi": "नंबर देखने के लिए पहले सहमति ज़रूरी है।",
        "mr": "नंबर पाहण्यासाठी आधी संमती आवश्यक आहे.",
        "en": "Contacts are locked until consent is given.",
    },
    "INVALID_ASSIGNMENT_STATE": {
        "hi": "इस नियुक्ति की स्थिति में यह बदलाव नहीं हो सकता।",
        "mr": "या नियुक्तीच्या स्थितीत हा बदल करता येणार नाही.",
        "en": "This action is not allowed in the assignment's current state.",
    },
    "INVALID_PROPOSAL": {
        "hi": "भाव का प्रस्ताव सही नहीं है।",
        "mr": "भावाचा प्रस्ताव योग्य नाही.",
        "en": "The proposal details are invalid.",
    },
    "INVALID_PROPOSAL_STATE": {
        "hi": "इस प्रस्ताव का जवाब पहले ही दिया जा चुका है।",
        "mr": "या प्रस्तावाला आधीच उत्तर दिले आहे.",
        "en": "This proposal is no longer pending.",
    },
    "PENDING_PROPOSAL_EXISTS": {
        "hi": "एक भाव प्रस्ताव का जवाब बाकी है।",
        "mr": "एका भाव प्रस्तावाचे उत्तर बाकी आहे.",
        "en": "A proposal is already awaiting a response.",
    },
    "PROPOSER_CANNOT_CONFIRM": {
        "hi": "प्रस्ताव भेजने वाला खुद उसे मंजूर नहीं कर सकता।",
        "mr": "प्रस्ताव पाठवणारा स्वतः तो मंजूर करू शकत नाही.",
        "en": "The proposer cannot confirm their own proposal.",
    },
    "PROPOSAL_ECHO_MISMATCH": {
        "hi": "रकम या भुगतान का तरीका प्रस्ताव से मेल नहीं खाता।",
        "mr": "रक्कम किंवा पैसे देण्याची पद्धत प्रस्तावाशी जुळत नाही.",
        "en": "The amount or payment basis does not match the proposal.",
    },
    "ALREADY_RESPONDED": {
        "hi": "आप इस प्रस्ताव का जवाब दे चुके हैं।",
        "mr": "तुम्ही या प्रस्तावाला उत्तर दिले आहे.",
        "en": "You have already responded to this proposal.",
    },
    "AGREEMENT_PARTY_REQUIRED": {
        "hi": "केवल चुने गए पक्ष इस प्रस्ताव पर कार्रवाई कर सकते हैं।",
        "mr": "फक्त निवडलेले पक्ष या प्रस्तावावर कृती करू शकतात.",
        "en": "Only assignment parties can act on this proposal.",
    },
    "AGREEMENT_ALREADY_CONFIRMED": {
        "hi": "यह भाव पहले ही पक्का हो चुका है। नया प्रस्ताव भेजें।",
        "mr": "हा भाव आधीच पक्का झाला आहे. नवीन प्रस्ताव पाठवा.",
        "en": "This agreement is already confirmed. Submit a new proposal.",
    },
    "RATING_REQUIRES_COMPLETED": {
        "hi": "रेटिंग देने से पहले काम पूरा होना चाहिए।",
        "mr": "रेटिंग देण्यापूर्वी काम पूर्ण झाले पाहिजे.",
        "en": "The assignment must be completed before it can be rated.",
    },
    "WORKERS_CANNOT_RATE_WORKERS": {
        "hi": "कामगार एक-दूसरे को रेटिंग नहीं दे सकते।",
        "mr": "कामगार एकमेकांना रेटिंग देऊ शकत नाहीत.",
        "en": "Workers cannot rate other workers.",
    },
    "INVALID_REVIEWEE": {
        "hi": "इस काम के लिए यह रेटिंग पाने वाला सही नहीं है।",
        "mr": "या कामासाठी हा रेटिंग घेणारा योग्य नाही.",
        "en": "This person cannot be rated for this assignment.",
    },
    "INVALID_RATING_CATEGORIES": {
        "hi": "रेटिंग के चुने गए विषय सही नहीं हैं।",
        "mr": "रेटिंगसाठी निवडलेले विषय योग्य नाहीत.",
        "en": "The selected rating categories are invalid.",
    },
    "INVALID_RATING": {
        "hi": "रेटिंग 1 से 5 सितारों के बीच होनी चाहिए।",
        "mr": "रेटिंग 1 ते 5 तार्‍यांदरम्यान असावी.",
        "en": "A rating must be between 1 and 5.",
    },
    "INVALID_PROFILE_ROLE": {
        "hi": "प्रोफ़ाइल की भूमिका सही नहीं है।",
        "mr": "प्रोफाइलची भूमिका योग्य नाही.",
        "en": "The profile role is invalid.",
    },
    "DUPLICATE_RATING": {
        "hi": "आप इस व्यक्ति को इस काम के लिए पहले ही रेट कर चुके हैं।",
        "mr": "तुम्ही या व्यक्तीला या कामासाठी आधीच रेट केले आहे.",
        "en": "You have already rated this person for this assignment.",
    },
    "RATING_EDIT_WINDOW_CLOSED": {
        "hi": "रेटिंग बदलने का 24 घंटे का समय खत्म हो गया है।",
        "mr": "रेटिंग बदलण्याची 24 तासांची वेळ संपली आहे.",
        "en": "The 24-hour rating edit window has closed.",
    },
    "INVALID_MODERATION_ACTION": {
        "hi": "रेटिंग के लिए मॉडरेशन कार्रवाई सही नहीं है।",
        "mr": "रेटिंगसाठी मॉडरेशन कृती योग्य नाही.",
        "en": "The rating moderation action is invalid.",
    },
    "INVALID_COMPLAINT_CATEGORY": {
        "hi": "शिकायत का विषय सही नहीं है।",
        "mr": "तक्रारीचा विषय योग्य नाही.",
        "en": "The complaint category is invalid.",
    },
    "INVALID_COMPLAINT_TARGET": {
        "hi": "शिकायत में चुना गया व्यक्ति इस काम का पक्ष नहीं है।",
        "mr": "तक्रारीत निवडलेली व्यक्ती या कामातील पक्ष नाही.",
        "en": "The complaint target is not a party to this assignment.",
    },
    "CANNOT_REPORT_OWN_RATING": {
        "hi": "आप अपनी रेटिंग की शिकायत नहीं कर सकते।",
        "mr": "तुम्ही स्वतःच्या रेटिंगची तक्रार करू शकत नाही.",
        "en": "You cannot report your own rating.",
    },
    "RATING_NOT_PUBLISHED": {
        "hi": "यह रेटिंग प्रकाशित नहीं है।",
        "mr": "ही रेटिंग प्रकाशित नाही.",
        "en": "This rating is not published.",
    },
    "INVALID_PAYMENT_PARTY": {
        "hi": "भुगतान पाने वाला इस नियुक्ति का स्वीकार किया हुआ पक्ष नहीं है।",
        "mr": "पैसे घेणारा या नियुक्तीतील स्वीकारलेला पक्ष नाही.",
        "en": "The payee is not an accepted party to this assignment.",
    },
    "INVALID_PAYMENT": {
        "hi": "भुगतान की रकम सही नहीं है।",
        "mr": "देयकाची रक्कम योग्य नाही.",
        "en": "The payment amount is invalid.",
    },
    "INVALID_PAYMENT_STATE": {
        "hi": "इस भुगतान की स्थिति में यह बदलाव नहीं हो सकता।",
        "mr": "या देयकाच्या स्थितीत हा बदल करता येणार नाही.",
        "en": "This action is not allowed in the payment's current state.",
    },
    "AI_PROVIDER_NOT_CONFIGURED": {
        "hi": "एजेंट की सुविधा अभी सेट नहीं है।",
        "mr": "एजंटची सुविधा सध्या सेट केलेली नाही.",
        "en": "The requested AI service is not configured.",
    },
    "LLM_REQUEST_FAILED": {
        "hi": "जवाब तैयार नहीं हो सका। फिर कोशिश करें।",
        "mr": "उत्तर तयार करता आले नाही. पुन्हा प्रयत्न करा.",
        "en": "The agent could not prepare a reply. Please try again.",
    },
    "LLM_INVALID_RESPONSE": {
        "hi": "एजेंट का जवाब पढ़ा नहीं जा सका।",
        "mr": "एजंटचे उत्तर वाचता आले नाही.",
        "en": "The agent provider returned an invalid response.",
    },
    "AGENT_RATE_LIMITED": {
        "hi": "आपने बहुत संदेश भेजे हैं। थोड़ी देर बाद कोशिश करें।",
        "mr": "तुम्ही खूप संदेश पाठवले आहेत. थोड्या वेळाने पुन्हा प्रयत्न करा.",
        "en": "You have sent too many messages. Please try again later.",
    },
    "CONVERSATION_NOT_FOUND": {
        "hi": "यह बातचीत नहीं मिली। नई बातचीत शुरू करें।",
        "mr": "हे संभाषण सापडले नाही. नवीन संभाषण सुरू करा.",
        "en": "Conversation not found.",
    },
    "PENDING_ACTION_NOT_FOUND": {
        "hi": "यह पुष्टि नहीं मिली।",
        "mr": "ही पुष्टी सापडली नाही.",
        "en": "Pending action not found.",
    },
    "ACTION_EXPIRED": {
        "hi": "पुष्टि का समय खत्म हो गया है। फिर से अनुरोध करें।",
        "mr": "पुष्टीची वेळ संपली. पुन्हा विनंती करा.",
        "en": "This confirmation has expired. Please request it again.",
    },
    "ACTION_ALREADY_RESOLVED": {
        "hi": "इस पुष्टि का जवाब पहले ही दिया जा चुका है।",
        "mr": "या पुष्टीला आधीच उत्तर दिले आहे.",
        "en": "This confirmation has already been resolved.",
    },
    "INVALID_TRANSLATION_TEXT": {
        "hi": "अनुवाद के लिए पाठ खाली नहीं हो सकता और 5,000 अक्षरों से छोटा होना चाहिए।",
        "mr": "भाषांतरासाठी मजकूर रिकामा नसावा आणि 5,000 अक्षरांपेक्षा लहान असावा.",
        "en": "Translation text must be non-empty and no longer than 5,000 characters.",
    },
    "INVALID_AGENT_MESSAGE": {
        "hi": "संदेश खाली नहीं हो सकता और 5,000 अक्षरों से छोटा होना चाहिए।",
        "mr": "संदेश रिकामा नसावा आणि 5,000 अक्षरांपेक्षा लहान असावा.",
        "en": "The message must be non-empty and no longer than 5,000 characters.",
    },
    "AGENT_MAX_STEPS": {
        "hi": "एक बार में पूरा नहीं हो सका। कृपया थोड़ी और जानकारी दें।",
        "mr": "एका वेळी पूर्ण करता आले नाही. कृपया थोडी अधिक माहिती द्या.",
        "en": "The request could not be completed in one turn. Please provide one more detail.",
    },
    "AGENT_TOOL_NOT_ALLOWED": {
        "hi": "यह कार्रवाई आपकी भूमिका या काम की स्थिति में उपलब्ध नहीं है।",
        "mr": "ही कृती तुमच्या भूमिकेसाठी किंवा कामाच्या स्थितीत उपलब्ध नाही.",
        "en": "This action is not available for your role or the current state.",
    },
    "INVALID_AGENT_TOOL": {
        "hi": "यह एजेंट कार्रवाई सही नहीं है।",
        "mr": "ही एजंट कृती योग्य नाही.",
        "en": "The agent action is invalid.",
    },
    "JOB_DETAILS_REQUIRED": {
        "hi": "काम पोस्ट करने से पहले बाकी जानकारी भरें।",
        "mr": "काम पोस्ट करण्यापूर्वी उर्वरित माहिती भरा.",
        "en": "Complete the missing job details before publishing.",
    },
}


def pick_language(accept_language: str | None) -> str:
    if not accept_language:
        return "hi"
    low = accept_language.lower()
    for lang in ("hi", "mr", "en"):
        if low.startswith(lang):
            return lang
    return "hi"


def localize(code: str, lang: str = "hi") -> str:
    entry = MESSAGES.get(code)
    if not entry:
        return code
    return entry.get(lang, entry.get("en", code))


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.custom_message = message
        self.details = details or {}


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    lang = pick_language(request.headers.get("accept-language"))
    msg = exc.custom_message or localize(exc.code, lang)
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": msg,
                "details": exc.details,
            }
        },
    )
