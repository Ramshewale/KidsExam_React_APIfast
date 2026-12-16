"""Idempotent starter curriculum seeder for Language Studio (English, German, Hindi, Marathi)."""
from database import Base, SessionLocal, engine, ensure_schema_columns
import models.user, models.exam  # register all mappers
from models.academic import AcademicClass, Chapter, Subject
from models.language import VocabularyWord
from models.question import Question, QuestionStatus


def _get_or_create_subject(db, class_id: int, name: str, language_code: str, proficiency_level: str):
    subj = (
        db.query(Subject)
        .filter(
            Subject.category == "LANGUAGE",
            Subject.language_code == language_code,
            Subject.name == name,
        )
        .first()
    )
    if not subj:
        subj = Subject(
            class_id=class_id,
            name=name,
            category="LANGUAGE",
            language_code=language_code,
            proficiency_level=proficiency_level,
            is_active=True,
        )
        db.add(subj)
        db.commit()
        db.refresh(subj)
    return subj


def _get_or_create_chapter(db, subject_id: int, name: str, unit_type: str, lesson_content: dict = None):
    ch = (
        db.query(Chapter)
        .filter(Chapter.subject_id == subject_id, Chapter.name == name)
        .first()
    )
    if not ch:
        ch = Chapter(
            subject_id=subject_id,
            name=name,
            unit_type=unit_type,
            lesson_content=lesson_content,
            is_active=True,
        )
        db.add(ch)
        db.commit()
        db.refresh(ch)
    elif lesson_content and not ch.lesson_content:
        ch.lesson_content = lesson_content
        ch.unit_type = unit_type
        db.commit()
    return ch


def _seed_words(db, chapter_id: int, words_list: list):
    existing = {
        w.word.strip().lower()
        for w in db.query(VocabularyWord).filter(VocabularyWord.chapter_id == chapter_id).all()
    }
    added = 0
    for item in words_list:
        if item["word"].strip().lower() in existing:
            continue
        existing.add(item["word"].strip().lower())
        db.add(VocabularyWord(chapter_id=chapter_id, status="Active", **item))
        added += 1
    db.commit()
    return added


def _seed_questions(db, chapter_id: int, questions_list: list):
    existing = {
        q.text.strip().lower()
        for q in db.query(Question).filter(Question.chapter_id == chapter_id).all()
    }
    added = 0
    for item in questions_list:
        if item["text"].strip().lower() in existing:
            continue
        existing.add(item["text"].strip().lower())
        options = item["options"]
        idx = item.get("correct_option_index", 0)
        correct_ans = item.get("correct_answer") or options[idx]
        db.add(
            Question(
                chapter_id=chapter_id,
                question_type=item.get("question_type", "MCQ"),
                text=item["text"],
                options=options,
                correct_option_index=idx,
                correct_answer=correct_ans,
                difficulty=item.get("difficulty", "Easy"),
                explanation=item.get("explanation"),
                metadata_json=item.get("metadata_json"),
                status=QuestionStatus.ACTIVE,
            )
        )
        added += 1
    db.commit()
    return added


def _q(text, options, correct_idx, difficulty="Easy", explanation="", q_type="MCQ", correct_answer=None, metadata=None):
    return {
        "text": text,
        "options": options,
        "correct_option_index": correct_idx,
        "correct_answer": correct_answer if correct_answer is not None else options[correct_idx],
        "difficulty": difficulty,
        "explanation": explanation,
        "question_type": q_type,
        "metadata_json": metadata,
    }


def seed_language_curriculum():
    Base.metadata.create_all(bind=engine)
    ensure_schema_columns()
    db = SessionLocal()
    try:
        studio_cls = db.query(AcademicClass).filter(AcademicClass.name == "Language Studio").first()
        if not studio_cls:
            studio_cls = AcademicClass(name="Language Studio", board="Global", is_active=True)
            db.add(studio_cls)
            db.commit()
            db.refresh(studio_cls)

        # =====================================================
        # 1. ENGLISH
        # =====================================================
        en_subj = _get_or_create_subject(db, studio_cls.id, "English Language Studio", "en", "Beginner – Intermediate")

        en_vocab_ch = _get_or_create_chapter(db, en_subj.id, "Power Vocabulary: Everyday & Academic Words", "VOCABULARY")
        _seed_words(db, en_vocab_ch.id, [
            {"word": "curious", "transliteration": "kyoor-ee-uhs", "meaning_en": "Eager to learn or know something", "part_of_speech": "adjective", "example_sentence": "The curious student asked many thoughtful questions.", "example_translation": "Eager to explore and discover.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "ancient", "transliteration": "ayn-shuhnt", "meaning_en": "Belonging to the very distant past", "part_of_speech": "adjective", "example_sentence": "We visited an ancient temple built 2,000 years ago.", "example_translation": "Very old / from long ago.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "generous", "transliteration": "jen-er-uhs", "meaning_en": "Willing to give and share freely", "part_of_speech": "adjective", "example_sentence": "She was generous enough to share her notes.", "example_translation": "Kind and giving.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "fragile", "transliteration": "fraj-uhl", "meaning_en": "Easily broken or damaged", "part_of_speech": "adjective", "example_sentence": "Handle the fragile glass vase carefully.", "example_translation": "Delicate / breakable.", "audio_lang": "en-US", "difficulty": "Medium"},
            {"word": "observe", "transliteration": "uhb-zurv", "meaning_en": "To watch carefully and notice details", "part_of_speech": "verb", "example_sentence": "Scientists observe how plants grow toward light.", "example_translation": "Watch attentively.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "courage", "transliteration": "kur-ij", "meaning_en": "Bravery in the face of fear or difficulty", "part_of_speech": "noun", "example_sentence": "It takes courage to speak in front of a large crowd.", "example_translation": "Bravery.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "whisper", "transliteration": "wis-per", "meaning_en": "To speak very softly using your breath", "part_of_speech": "verb", "example_sentence": "Please whisper inside the quiet library.", "example_translation": "Speak quietly.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "protect", "transliteration": "pruh-tekt", "meaning_en": "To keep safe from harm or injury", "part_of_speech": "verb", "example_sentence": "Trees help protect the soil from erosion.", "example_translation": "Guard or keep safe.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "harvest", "transliteration": "har-vist", "meaning_en": "To gather ripe crops from the fields", "part_of_speech": "verb / noun", "example_sentence": "Farmers harvest wheat in the spring.", "example_translation": "Collect crops.", "audio_lang": "en-US", "difficulty": "Medium"},
            {"word": "polite", "transliteration": "puh-lyt", "meaning_en": "Showing good manners and respect", "part_of_speech": "adjective", "example_sentence": "Saying 'thank you' is a polite habit.", "example_translation": "Courteous and respectful.", "audio_lang": "en-US", "difficulty": "Easy"},
            {"word": "persuade", "transliteration": "per-swayd", "meaning_en": "To convince someone to do or believe something", "part_of_speech": "verb", "example_sentence": "She tried to persuade her friend to join the chess club.", "example_translation": "Convince.", "audio_lang": "en-US", "difficulty": "Hard"},
            {"word": "abundant", "transliteration": "uh-buhn-duhnt", "meaning_en": "Existing in very large quantities", "part_of_speech": "adjective", "example_sentence": "Sunshine is abundant during summer.", "example_translation": "Plentiful.", "audio_lang": "en-US", "difficulty": "Hard"},
        ])
        _seed_questions(db, en_vocab_ch.id, [
            _q("What does the word 'fragile' mean?", ["Very heavy", "Easily broken or damaged", "Extremely loud", "Always happy"], 1, "Easy", "'Fragile' describes delicate items like glass that break easily.", metadata={"audio_text": "fragile", "audio_lang": "en-US"}),
            _q("Which word is an ANTONYM (opposite) of 'ancient'?", ["Historic", "Modern", "Old", "Dusty"], 1, "Easy", "'Ancient' means very old, while 'modern' means belonging to the present time."),
            _q("Which word best completes the sentence: 'A ___ person gladly shares with others.'", ["selfish", "generous", "fragile", "timid"], 1, "Easy", "'Generous' means willing to share and give freely."),
            _q("What is the closest SYNONYM of 'observe'?", ["Ignore", "Watch carefully", "Forget", "Hide"], 1, "Medium", "To observe means to notice or watch carefully."),
            _q("Type the English word that means 'bravery in the face of fear' (starts with c):", ["courage"], 0, "Medium", "'Courage' means bravery.", q_type="TYPED_WORD", correct_answer="courage", metadata={"accepted_answers": ["courage"]}),
            _q("Which word means 'existing in very large quantities'?", ["Scarce", "Abundant", "Fragile", "Polite"], 1, "Hard", "'Abundant' means plentiful or existing in large amounts."),
            _q("Choose the best synonym for 'persuade':", ["Convince", "Prevent", "Refuse", "Destroy"], 0, "Hard", "To persuade someone means to convince them."),
            _q("Arrange the words to form a natural English sentence:", ["curious", "The", "asked", "questions.", "student"], 0, "Medium", "Subject 'The curious student' + verb 'asked' + object 'questions.'", q_type="SENTENCE_ORDER", correct_answer="The curious student asked questions.", metadata={"word_tiles": ["curious", "The", "asked", "questions.", "student"]}),
            _q("Which word means 'to speak very softly'?", ["Shout", "Whisper", "Roar", "Argue"], 1, "Easy", "'Whisper' means speaking very softly."),
            _q("If you keep a younger sibling safe from harm, you ___ them.", ["protect", "harvest", "whisper", "ignore"], 0, "Medium", "'Protect' means to keep safe from harm."),
        ])

        en_gram1_lesson = {
            "title": "Parts of Speech & Verb Tenses",
            "summary": "Every word in an English sentence plays a specific role (Part of Speech), and verbs change form (Tense) to show whether an action happens in the past, present, or future.",
            "rules": [
                {"heading": "Nouns & Pronouns", "detail": "Nouns name people, places, things, or ideas (book, courage). Pronouns replace nouns (he, she, they, it)."},
                {"heading": "Verbs & Tenses", "detail": "Verbs show action or state. Present (plays), Past (played / went), Future (will play)."},
                {"heading": "Adjectives vs Adverbs", "detail": "Adjectives describe nouns (a quick fox). Adverbs describe verbs or adjectives and often end in -ly (ran quickly)."},
            ],
            "tables": [
                {
                    "title": "Simple Tenses Quick Reference",
                    "headers": ["Tense", "When Used", "Example"],
                    "rows": [
                        ["Simple Present", "Habits & general truths", "She reads every day."],
                        ["Simple Past", "Completed action in the past", "She read a book yesterday."],
                        ["Simple Future", "Action that will happen later", "She will read tomorrow."],
                    ],
                }
            ],
            "examples": [
                {"sentence": "The bright student solved the puzzle quickly.", "translation": "bright = adjective (describes student); solved = past verb; quickly = adverb (describes solved)."},
                {"sentence": "They will travel to Berlin next month.", "translation": "will travel = simple future tense."},
            ],
            "tips": [
                "With 'he', 'she', or 'it' in Simple Present, add -s or -es to the verb (She walks, NOT She walk).",
                "Never use 'did' with a past-tense verb: say 'Did you go?' rather than 'Did you went?'",
            ],
        }
        en_gram1_ch = _get_or_create_chapter(db, en_subj.id, "Parts of Speech & Verb Tenses", "GRAMMAR", en_gram1_lesson)
        _seed_questions(db, en_gram1_ch.id, [
            _q("Identify the ADVERB in the sentence: 'The cheetah ran swiftly across the field.'", ["cheetah", "ran", "swiftly", "field"], 2, "Easy", "'Swiftly' describes how the cheetah ran (modifies the verb 'ran')."),
            _q("Fill in the blank: 'Maya ___ to school by bus every morning.'", ["go", "goes", "going", "gone"], 1, "Easy", "Singular third-person subject 'Maya' takes -es in Simple Present: 'goes'.", q_type="FILL_BLANK"),
            _q("Which sentence is in the Simple Past tense?", ["He writes a letter.", "He wrote a letter yesterday.", "He will write a letter.", "He is writing a letter."], 1, "Easy", "'Wrote' is the simple past form of 'write'."),
            _q("Fill in the blank: 'Did you ___ your homework last night?'", ["finished", "finish", "finishes", "finishing"], 1, "Medium", "After 'Did', always use the base form of the verb ('finish').", q_type="FILL_BLANK"),
            _q("Which word is an ADJECTIVE in: 'An honest boy returned the lost wallet.'?", ["returned", "wallet", "honest", "boy"], 2, "Medium", "'Honest' (and 'lost') describe nouns, making them adjectives."),
            _q("Arrange the words to build a grammatically correct future-tense sentence:", ["visit", "will", "museum", "We", "the", "tomorrow."], 0, "Medium", "Subject 'We' + auxiliary 'will' + base verb 'visit' + object + time.", q_type="SENTENCE_ORDER", correct_answer="We will visit the museum tomorrow.", metadata={"word_tiles": ["visit", "will", "museum", "We", "the", "tomorrow."]}),
            _q("Choose the correct verb: 'Neither Riya nor her friends ___ coming to the picnic.'", ["is", "are", "was", "has"], 1, "Hard", "With 'neither...nor', the verb agrees with the nearer subject ('friends' → plural → 'are')."),
            _q("Identify the collective noun in: 'A flock of birds flew over the lake.'", ["birds", "flock", "flew", "lake"], 1, "Medium", "'Flock' names a group of birds as a single unit."),
            _q("Fill in the blank: 'By the time we arrived, the train ___ already left.'", ["has", "had", "was", "have"], 1, "Hard", "Past Perfect ('had left') shows an action completed before another past action ('arrived').", q_type="FILL_BLANK"),
            _q("Which sentence uses 'their', 'there', or 'they're' correctly?", ["Their going to the park.", "Put the books over there.", "They're dog is friendly.", "There happy today."], 1, "Medium", "'There' refers to a place; 'They're' = they are; 'Their' shows possession."),
        ])

        en_gram2_lesson = {
            "title": "Articles (a, an, the) & Prepositions",
            "summary": "Articles tell us whether a noun is general or specific, while prepositions show relationships of time, place, and direction.",
            "rules": [
                {"heading": "a vs an (Sound Rule!)", "detail": "Use 'an' before vowel SOUNDS (an apple, an hour, an honest man) and 'a' before consonant SOUNDS (a university, a European city)."},
                {"heading": "Definite Article 'the'", "detail": "Use 'the' for specific things already known, unique objects (the sun, the moon), and superlatives (the tallest)."},
                {"heading": "Prepositions of Time: at, on, in", "detail": "'at' for exact clock times (at 5 PM); 'on' for days/dates (on Monday); 'in' for months/years/seasons (in July, in 2026)."},
            ],
            "tables": [
                {
                    "title": "Time Prepositions",
                    "headers": ["Preposition", "Used For", "Examples"],
                    "rows": [
                        ["AT", "Exact times & night", "at 7:30 AM, at noon, at night"],
                        ["ON", "Days & specific dates", "on Friday, on 15th August"],
                        ["IN", "Months, years, parts of day", "in March, in 2026, in the morning"],
                    ],
                }
            ],
            "examples": [
                {"sentence": "She waited for an hour at the station.", "translation": "'hour' starts with a silent 'h' (vowel sound), so we use 'an'."},
                {"sentence": "Our exam starts at 9 AM on Monday.", "translation": "Exact time uses 'at'; day of week uses 'on'."},
            ],
            "tips": ["Always listen to the starting SOUND of the word, not just the first letter ('a uniform' starts with a 'yoo' sound)."],
        }
        en_gram2_ch = _get_or_create_chapter(db, en_subj.id, "Articles & Prepositions", "GRAMMAR", en_gram2_lesson)
        _seed_questions(db, en_gram2_ch.id, [
            _q("Choose the correct article: 'He is ___ honest officer.'", ["a", "an", "the", "no article"], 1, "Easy", "'Honest' begins with a vowel sound (silent h), so it takes 'an'.", q_type="FILL_BLANK"),
            _q("Choose the correct article: 'My sister studies at ___ university in Pune.'", ["an", "a", "the", "no article"], 1, "Medium", "'University' begins with a consonant 'yoo' sound, so we use 'a'.", q_type="FILL_BLANK"),
            _q("Fill in the blank: 'The science fair begins ___ Monday morning.'", ["in", "at", "on", "to"], 2, "Easy", "Days of the week always take the preposition 'on'.", q_type="FILL_BLANK"),
            _q("Fill in the blank: 'We usually eat dinner ___ 8:00 PM.'", ["on", "in", "at", "by"], 2, "Easy", "Exact clock times take 'at'.", q_type="FILL_BLANK"),
            _q("Choose the correct preposition: 'The cat jumped ___ the table.' (onto the top surface)", ["into", "onto", "between", "among"], 1, "Medium", "'Onto' expresses movement to the top surface of something."),
            _q("Fill in the blank: 'Distribute these sweets ___ the four children.'", ["between", "among", "into", "onto"], 1, "Medium", "Use 'between' for two and 'among' for more than two.", q_type="FILL_BLANK"),
            _q("Choose the correct sentence:", ["She is good in mathematics.", "She is good at mathematics.", "She is good on mathematics.", "She is good for mathematics."], 1, "Hard", "The standard collocation is 'good at' a subject or skill."),
            _q("Fill in the blank: '___ Pacific Ocean is the deepest ocean on Earth.'", ["A", "An", "The", "No article"], 2, "Medium", "Names of oceans, seas, and rivers take 'the'.", q_type="FILL_BLANK"),
            _q("Arrange the words to form a correct sentence:", ["in", "flowers", "The", "bloom", "spring."], 0, "Easy", "Seasons take 'in': 'The flowers bloom in spring.'", q_type="SENTENCE_ORDER", correct_answer="The flowers bloom in spring.", metadata={"word_tiles": ["in", "flowers", "The", "bloom", "spring."]}),
            _q("Fill in the blank: 'He has been living here ___ 2019.'", ["for", "since", "from", "by"], 1, "Hard", "Use 'since' for a starting point in time (2019) and 'for' for a duration (5 years).", q_type="FILL_BLANK"),
        ])

        # =====================================================
        # 2. GERMAN (Deutsch)
        # =====================================================
        de_subj = _get_or_create_subject(db, studio_cls.id, "German (Deutsch)", "de", "Beginner (A1)")

        de_vocab_ch = _get_or_create_chapter(db, de_subj.id, "Greetings, Food & Everyday Nouns", "VOCABULARY")
        _seed_words(db, de_vocab_ch.id, [
            {"word": "der Apfel", "transliteration": "dehr AHP-fel", "meaning_en": "the apple", "part_of_speech": "noun", "gender_or_article": "der", "plural_form": "die Äpfel", "example_sentence": "Ich esse jeden Tag einen Apfel.", "example_translation": "I eat an apple every day.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "das Buch", "transliteration": "dahs BOOKH", "meaning_en": "the book", "part_of_speech": "noun", "gender_or_article": "das", "plural_form": "die Bücher", "example_sentence": "Das Buch liegt auf dem Tisch.", "example_translation": "The book is lying on the table.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "die Schule", "transliteration": "dee SHOO-leh", "meaning_en": "the school", "part_of_speech": "noun", "gender_or_article": "die", "plural_form": "die Schulen", "example_sentence": "Wir gehen gern in die Schule.", "example_translation": "We like going to school.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "das Wasser", "transliteration": "dahs VAH-ser", "meaning_en": "the water", "part_of_speech": "noun", "gender_or_article": "das", "example_sentence": "Ich trinke ein Glas Wasser.", "example_translation": "I drink a glass of water.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "der Freund", "transliteration": "dehr FROYND", "meaning_en": "the friend (male)", "part_of_speech": "noun", "gender_or_article": "der", "plural_form": "die Freunde", "example_sentence": "Mein Freund wohnt in München.", "example_translation": "My friend lives in Munich.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "die Katze", "transliteration": "dee KAHT-seh", "meaning_en": "the cat", "part_of_speech": "noun", "gender_or_article": "die", "plural_form": "die Katzen", "example_sentence": "Die Katze schläft auf dem Sofa.", "example_translation": "The cat sleeps on the sofa.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "Guten Morgen", "transliteration": "GOO-ten MOR-gen", "meaning_en": "Good morning", "part_of_speech": "phrase", "example_sentence": "Guten Morgen! Wie geht es dir?", "example_translation": "Good morning! How are you?", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "Danke schön", "transliteration": "DAHN-keh shurn", "meaning_en": "Thank you very much", "part_of_speech": "phrase", "example_sentence": "Danke schön für deine Hilfe!", "example_translation": "Thank you very much for your help!", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "lernen", "transliteration": "LEHR-nen", "meaning_en": "to learn", "part_of_speech": "verb", "example_sentence": "Ich lerne Deutsch mit Spaß.", "example_translation": "I learn German with fun.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "groß", "transliteration": "grohss", "meaning_en": "big / tall", "part_of_speech": "adjective", "example_sentence": "Der Elefant ist sehr groß.", "example_translation": "The elephant is very big.", "audio_lang": "de-DE", "difficulty": "Medium"},
            {"word": "das Haus", "transliteration": "dahs HOWS", "meaning_en": "the house", "part_of_speech": "noun", "gender_or_article": "das", "plural_form": "die Häuser", "example_sentence": "Unser Haus hat einen Garten.", "example_translation": "Our house has a garden.", "audio_lang": "de-DE", "difficulty": "Easy"},
            {"word": "der Hund", "transliteration": "dehr HOONT", "meaning_en": "the dog", "part_of_speech": "noun", "gender_or_article": "der", "plural_form": "die Hunde", "example_sentence": "Der Hund läuft im Park.", "example_translation": "The dog runs in the park.", "audio_lang": "de-DE", "difficulty": "Easy"},
        ])
        _seed_questions(db, de_vocab_ch.id, [
            _q("What does 'das Buch' mean in English?", ["the table", "the book", "the school", "the water"], 1, "Easy", "'Das Buch' means 'the book' (plural: die Bücher).", metadata={"audio_text": "das Buch", "audio_lang": "de-DE"}),
            _q("Which German word means 'the apple'?", ["die Katze", "der Hund", "der Apfel", "das Haus"], 2, "Easy", "'Der Apfel' is masculine and means 'the apple'.", metadata={"audio_text": "der Apfel", "audio_lang": "de-DE"}),
            _q("How do you say 'Good morning' in German?", ["Gute Nacht", "Guten Morgen", "Auf Wiedersehen", "Danke schön"], 1, "Easy", "'Guten Morgen' means 'Good morning'."),
            _q("What is the English meaning of the verb 'lernen'?", ["to sleep", "to drink", "to learn", "to run"], 2, "Easy", "'Lernen' means 'to learn'."),
            _q("Type the German adjective for 'big / tall' (remember the Eszett ß!):", ["groß"], 0, "Medium", "'groß' means big or tall.", q_type="TYPED_WORD", correct_answer="groß", metadata={"accepted_answers": ["groß", "gross"], "char_chips": ["ä", "ö", "ü", "ß"]}),
            _q("What is the plural form of 'das Buch'?", ["die Buchs", "die Bücher", "der Bücher", "das Büche"], 1, "Hard", "'Das Buch' takes an umlaut + -er in the plural: 'die Bücher'."),
            _q("What does 'die Schule' mean?", ["the shoe", "the school", "the chair", "the soup"], 1, "Easy", "'Die Schule' means 'the school'."),
            _q("Arrange the German words to say 'I learn German.':", ["Deutsch.", "Ich", "lerne"], 0, "Medium", "In a German statement, the conjugated verb 'lerne' stands in position 2.", q_type="SENTENCE_ORDER", correct_answer="Ich lerne Deutsch.", metadata={"word_tiles": ["Deutsch.", "Ich", "lerne"]}),
            _q("Which phrase means 'Thank you very much'?", ["Bitte sehr", "Danke schön", "Entschuldigung", "Guten Tag"], 1, "Easy", "'Danke schön' means 'Thank you very much'."),
            _q("What is the English meaning of 'das Wasser'?", ["the air", "the fire", "the water", "the bread"], 2, "Easy", "'Das Wasser' means 'the water'."),
        ])

        de_gram_lesson = {
            "title": "German Articles (der, die, das) & Verb Conjugation",
            "summary": "Every German noun is capitalized and has one of three grammatical genders: masculine (der), feminine (die), or neuter (das). Verbs change endings to match the subject, and the conjugated verb always sits in Position 2 in statements.",
            "rules": [
                {"heading": "Three Genders: der, die, das", "detail": "der (masculine: der Apfel, der Hund), die (feminine: die Katze, die Schule), das (neuter: das Buch, das Haus). ALL plural nouns use 'die'."},
                {"heading": "Regular Present Tense Endings", "detail": "Take the verb stem (lern- from lernen) and add: ich -e, du -st, er/sie/es -t, wir -en, ihr -t, sie/Sie -en."},
                {"heading": "V2 Rule (Verb Second)", "detail": "In normal German statements, the conjugated verb is ALWAYS the 2nd element: 'Ich lerne Deutsch' or 'Heute lerne ich Deutsch.'"},
            ],
            "tables": [
                {
                    "title": "Present Tense: lernen (to learn) & sein (to be)",
                    "headers": ["Pronoun", "lernen", "sein (irregular)"],
                    "rows": [
                        ["ich (I)", "lerne", "bin"],
                        ["du (you, singular)", "lernst", "bist"],
                        ["er / sie / es (he/she/it)", "lernt", "ist"],
                        ["wir (we)", "lernen", "sind"],
                        ["ihr (you, plural)", "lernt", "seid"],
                        ["sie / Sie (they / formal)", "lernen", "sind"],
                    ],
                }
            ],
            "examples": [
                {"sentence": "Der Hund ist groß.", "translation": "The dog is big."},
                {"sentence": "Wir lernen zusammen Deutsch.", "translation": "We are learning German together."},
                {"sentence": "Du trinkst Wasser.", "translation": "You drink water."},
            ],
            "tips": [
                "Always memorize every German noun together with its article (say 'das Buch', not just 'Buch').",
                "In German, ALL nouns start with a capital letter—even in the middle of a sentence!",
            ],
        }
        de_gram_ch = _get_or_create_chapter(db, de_subj.id, "Articles (der/die/das) & Present Tense", "GRAMMAR", de_gram_lesson)
        _seed_questions(db, de_gram_ch.id, [
            _q("Choose the correct definite article for 'Buch' (book):", ["der", "die", "das", "den"], 2, "Easy", "'Buch' is neuter, so it takes 'das Buch'.", q_type="FILL_BLANK"),
            _q("Choose the correct definite article for ANY plural noun in German (e.g., ___ Bücher):", ["der", "die", "das", "ein"], 1, "Easy", "All plural nouns in the nominative case use 'die'.", q_type="FILL_BLANK"),
            _q("Conjugate 'lernen' for 'ich': Ich ___ Deutsch.", ["lerne", "lernst", "lernt", "lernen"], 0, "Easy", "With 'ich', regular verbs end in -e: 'ich lerne'.", q_type="FILL_BLANK"),
            _q("Conjugate 'lernen' for 'du': Du ___ schnell!", ["lerne", "lernst", "lernt", "lernen"], 1, "Easy", "With 'du', regular verbs end in -st: 'du lernst'.", q_type="FILL_BLANK"),
            _q("Conjugate 'sein' (to be) for 'wir': Wir ___ Freunde.", ["bin", "bist", "ist", "sind"], 3, "Medium", "'wir' takes 'sind': Wir sind Freunde (We are friends).", q_type="FILL_BLANK"),
            _q("Which rule is true about German nouns?", ["Only names of people are capitalized", "All nouns are capitalized", "Nouns are never capitalized", "Only plural nouns are capitalized"], 1, "Easy", "In German, every noun starts with a capital letter."),
            _q("Arrange the words using German V2 word order ('Today I learn German.'):", ["ich", "Heute", "Deutsch.", "lerne"], 0, "Hard", "With 'Heute' in position 1, the verb 'lerne' MUST stay in position 2: 'Heute lerne ich Deutsch.'", q_type="SENTENCE_ORDER", correct_answer="Heute lerne ich Deutsch.", metadata={"word_tiles": ["ich", "Heute", "Deutsch.", "lerne"]}),
            _q("Fill in the blank with the right form of 'sein': Er ___ mein Freund.", ["bin", "bist", "ist", "sind"], 2, "Easy", "Third-person singular 'er/sie/es' uses 'ist'.", q_type="FILL_BLANK"),
            _q("Choose the correct indefinite article for 'die Katze' (feminine): Das ist ___ Katze.", ["ein", "eine", "einen", "eines"], 1, "Medium", "Feminine nouns take 'eine' in the nominative case.", q_type="FILL_BLANK"),
            _q("Conjugate 'trinken' for 'ihr' (you all): Ihr ___ Wasser.", ["trinke", "trinkst", "trinkt", "trinken"], 2, "Medium", "The 'ihr' ending is -t: 'ihr trinkt'.", q_type="FILL_BLANK"),
        ])

        # =====================================================
        # 3. HINDI (हिन्दी)
        # =====================================================
        hi_subj = _get_or_create_subject(db, studio_cls.id, "Hindi (हिन्दी)", "hi", "Beginner (A1)")

        hi_vocab_ch = _get_or_create_chapter(db, hi_subj.id, "Daily Words, Family & Nature (दैनिक शब्द)", "VOCABULARY")
        _seed_words(db, hi_vocab_ch.id, [
            {"word": "पानी", "transliteration": "paani", "meaning_en": "water", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "मुझे एक गिलास पानी दो।", "example_transliteration": "Mujhe ek gilaas paani do.", "example_translation": "Give me a glass of water.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "किताब", "transliteration": "kitaab", "meaning_en": "book", "part_of_speech": "noun", "gender_or_article": "स्त्रीलिंग (F)", "plural_form": "किताबें (kitaaben)", "example_sentence": "यह एक अच्छी किताब है।", "example_transliteration": "Yah ek achchhee kitaab hai.", "example_translation": "This is a good book.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "घर", "transliteration": "ghar", "meaning_en": "house / home", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "मेरा घर बहुत सुंदर है।", "example_transliteration": "Meraa ghar bahut sundar hai.", "example_translation": "My house is very beautiful.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "दोस्त", "transliteration": "dost", "meaning_en": "friend", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "रोहन मेरा सबसे अच्छा दोस्त है।", "example_transliteration": "Rohan meraa sabse achchhaa dost hai.", "example_translation": "Rohan is my best friend.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "माँ", "transliteration": "maa", "meaning_en": "mother", "part_of_speech": "noun", "gender_or_article": "स्त्रीलिंग (F)", "example_sentence": "माँ स्वादिष्ट खाना बनाती हैं।", "example_transliteration": "Maa svaadisht khaanaa banaatee hain.", "example_translation": "Mother cooks delicious food.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "सूरज", "transliteration": "sooraj", "meaning_en": "sun", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "सूरज पूरब से निकलता है।", "example_transliteration": "Sooraj poorab se nikaltaa hai.", "example_translation": "The sun rises in the east.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "पेड़", "transliteration": "ped", "meaning_en": "tree", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "पेड़ हमें छाया और फल देते हैं।", "example_transliteration": "Ped hamen chhaayaa aur phal dete hain.", "example_translation": "Trees give us shade and fruit.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "नमस्ते", "transliteration": "namaste", "meaning_en": "hello / greetings", "part_of_speech": "phrase", "example_sentence": "नमस्ते, आप कैसे हैं?", "example_transliteration": "Namaste, aap kaise hain?", "example_translation": "Hello, how are you?", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "धन्यवाद", "transliteration": "dhanyavaad", "meaning_en": "thank you", "part_of_speech": "phrase", "example_sentence": "आपकी मदद के लिए धन्यवाद।", "example_transliteration": "Aapkee madad ke liye dhanyavaad.", "example_translation": "Thank you for your help.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "पढ़ना", "transliteration": "padhnaa", "meaning_en": "to read / to study", "part_of_speech": "verb", "example_sentence": "मुझे हिंदी पढ़ना पसंद है।", "example_transliteration": "Mujhe Hindee padhnaa pasand hai.", "example_translation": "I like reading Hindi.", "audio_lang": "hi-IN", "difficulty": "Medium"},
            {"word": "फूल", "transliteration": "phool", "meaning_en": "flower", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "बगीचे में सुंदर फूल खिले हैं।", "example_transliteration": "Bageeche men sundar phool khile hain.", "example_translation": "Beautiful flowers have bloomed in the garden.", "audio_lang": "hi-IN", "difficulty": "Easy"},
            {"word": "आकाश", "transliteration": "aakaash", "meaning_en": "sky", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "आकाश का रंग नीला है।", "example_transliteration": "Aakaash kaa rang neelaa hai.", "example_translation": "The color of the sky is blue.", "audio_lang": "hi-IN", "difficulty": "Medium"},
        ])
        _seed_questions(db, hi_vocab_ch.id, [
            _q("What does 'पानी' (paani) mean in English?", ["fire", "water", "sky", "tree"], 1, "Easy", "'पानी' (paani) means 'water'.", metadata={"transliteration": "paani", "audio_text": "पानी", "audio_lang": "hi-IN"}),
            _q("Which Hindi word means 'book'?", ["घर (ghar)", "किताब (kitaab)", "पेड़ (ped)", "फूल (phool)"], 1, "Easy", "'किताब' (kitaab) means 'book'."),
            _q("What is the English meaning of 'धन्यवाद' (dhanyavaad)?", ["Hello", "Sorry", "Thank you", "Goodbye"], 2, "Easy", "'धन्यवाद' means 'thank you'.", metadata={"transliteration": "dhanyavaad", "audio_text": "धन्यवाद", "audio_lang": "hi-IN"}),
            _q("Which Hindi word means 'tree'?", ["सूरज (sooraj)", "पेड़ (ped)", "आकाश (aakaash)", "दोस्त (dost)"], 1, "Easy", "'पेड़' (ped) means 'tree'."),
            _q("What does the verb 'पढ़ना' (padhnaa) mean?", ["to sleep", "to eat", "to read / study", "to run"], 2, "Medium", "'पढ़ना' means 'to read' or 'to study'."),
            _q("Which word means 'sun' in Hindi?", ["चाँद (chaand)", "तारा (taaraa)", "सूरज (sooraj)", "बादल (baadal)"], 2, "Easy", "'सूरज' (sooraj) means 'sun'."),
            _q("Arrange the Hindi words to say 'This is my house.' (यह मेरा घर है।):", ["मेरा", "यह", "है।", "घर"], 0, "Medium", "Hindi follows Subject–Object–Verb order: 'यह मेरा घर है।'", q_type="SENTENCE_ORDER", correct_answer="यह मेरा घर है।", metadata={"word_tiles": ["मेरा", "यह", "है।", "घर"], "transliteration": "Yah meraa ghar hai."}),
            _q("What is the plural of 'किताब' (kitaab)?", ["किताबों", "किताबें", "किताबा", "किताबी"], 1, "Medium", "Feminine consonant-ending nouns like 'किताब' add '-एँ' → 'किताबें'."),
            _q("What does 'आकाश' (aakaash) mean?", ["Earth", "Ocean", "Sky", "Mountain"], 2, "Medium", "'आकाश' means 'sky'."),
            _q("Choose the meaning of 'दोस्त' (dost):", ["Enemy", "Teacher", "Friend", "Neighbor"], 2, "Easy", "'दोस्त' means 'friend'."),
        ])

        hi_gram_lesson = {
            "title": "लिंग, वचन और कारक (Gender, Number & Postpositions)",
            "summary": "Hindi has two grammatical genders (पुल्लिंग Masculine and स्त्रीलिंग Feminine), two numbers (एकवचन Singular and बहुवचन Plural), and places postpositions (में, पर, को, से) AFTER the noun rather than before it.",
            "rules": [
                {"heading": "लिंग (Gender): पुल्लिंग vs स्त्रीलिंग", "detail": "Hindi has only 2 genders. Many '-आ' ending nouns are masculine (लड़का, कमरा) and '-ई' ending nouns are feminine (लड़की, नदी). Adjectives & verbs agree with gender!"},
                {"heading": "वचन (Number): एकवचन → बहुवचन", "detail": "Masculine '-आ' nouns change to '-ए' (लड़का → लड़के). Feminine consonant nouns add '-एँ' (किताब → किताबें), and '-ई' nouns change to '-इयाँ' (लड़की → लड़कियाँ)."},
                {"heading": "SOV Word Order & Postpositions", "detail": "Hindi puts the verb at the END (मैं किताब पढ़ता हूँ) and uses postpositions after nouns (मेज़ पर = on the table)."},
            ],
            "tables": [
                {
                    "title": "Common Gender & Plural Patterns",
                    "headers": ["Singular", "Gender", "Plural"],
                    "rows": [
                        ["लड़का (ladkaa - boy)", "पुल्लिंग (M)", "लड़के (ladke)"],
                        ["लड़की (ladkee - girl)", "स्त्रीलिंग (F)", "लड़कियाँ (ladkiyaan)"],
                        ["किताब (kitaab - book)", "स्त्रीलिंग (F)", "किताबें (kitaaben)"],
                        ["घर (ghar - house)", "पुल्लिंग (M)", "घर (ghar - unchanged)"],
                    ],
                }
            ],
            "examples": [
                {"sentence": "लड़का किताब पढ़ता है।", "transliteration": "Ladkaa kitaab padhtaa hai.", "translation": "The boy reads a book. (Masculine verb: पढ़ता)"},
                {"sentence": "लड़की किताब पढ़ती है।", "transliteration": "Ladkee kitaab padhtee hai.", "translation": "The girl reads a book. (Feminine verb: पढ़ती)"},
                {"sentence": "किताब मेज़ पर है।", "transliteration": "Kitaab mez par hai.", "translation": "The book is on the table."},
            ],
            "tips": [
                "Always check who is performing the action to pick '-ता' (masculine) or '-ती' (feminine) in present habitual tense!",
                "Unlike English ('on the table'), Hindi says 'table on' (मेज़ पर).",
            ],
        }
        hi_gram_ch = _get_or_create_chapter(db, hi_subj.id, "लिंग, वचन और कारक (Gender, Number & Postpositions)", "GRAMMAR", hi_gram_lesson)
        _seed_questions(db, hi_gram_ch.id, [
            _q("How many grammatical genders exist in Hindi?", ["One", "Two (पुल्लिंग and स्त्रीलिंग)", "Three", "Four"], 1, "Easy", "Hindi has two grammatical genders: पुल्लिंग (Masculine) and स्त्रीलिंग (Feminine)."),
            _q("Choose the correct verb form: 'सीता रोज़ स्कूल ___ है।' (Seeta goes to school daily.)", ["जाता (jaataa)", "जाती (jaatee)", "जाते (jaate)", "जाऊँ (jaaoon)"], 1, "Easy", "Seeta is feminine singular, so the verb ends in '-ती' → 'जाती'.", q_type="FILL_BLANK"),
            _q("What is the plural of 'लड़का' (ladkaa)?", ["लड़काएँ", "लड़के", "लड़कियाँ", "लड़कों"], 1, "Easy", "Masculine '-आ' nouns change '-आ' to '-ए': लड़का → लड़के."),
            _q("What is the plural of 'लड़की' (ladkee)?", ["लड़के", "लड़कें", "लड़कियाँ", "लड़का"], 2, "Medium", "Feminine '-ई' nouns change to '-इयाँ': लड़की → लड़कियाँ."),
            _q("Fill in the right postposition: 'बच्चे बगीचे ___ खेल रहे हैं।' (Children are playing IN the garden.)", ["पर (par)", "में (men)", "को (ko)", "से (se)"], 1, "Easy", "'में' means 'in / inside'.", q_type="FILL_BLANK"),
            _q("Fill in the right possessive word: 'यह राम ___ किताब है।' (This is Ram's book.)", ["का (kaa)", "की (kee)", "के (ke)", "को (ko)"], 1, "Hard", "'का/की/के' agrees with the possessed noun ('किताब' is feminine), so we use 'की'.", q_type="FILL_BLANK"),
            _q("Identify the gender of 'नदी' (nadi - river):", ["पुल्लिंग (Masculine)", "स्त्रीलिंग (Feminine)", "नपुंसकलिंग (Neuter)", "Both"], 1, "Medium", "'नदी' is feminine (स्त्रीलिंग): बड़ी नदी बहती है।"),
            _q("Arrange the words to say 'The book is on the table.' (किताब मेज़ पर है।):", ["पर", "मेज़", "है।", "किताब"], 0, "Medium", "Hindi puts postposition 'पर' after 'मेज़' and verb 'है' at the end.", q_type="SENTENCE_ORDER", correct_answer="किताब मेज़ पर है।", metadata={"word_tiles": ["पर", "मेज़", "है।", "किताब"], "transliteration": "Kitaab mez par hai."}),
            _q("Choose the correct pronoun + verb: 'हम कल दिल्ली ___।' (We will go to Delhi tomorrow.)", ["जाऊँगा", "जाएगा", "जाएँगे", "जाती"], 2, "Hard", "'हम' (we, plural) takes 'जाएँगे' in future tense.", q_type="FILL_BLANK"),
            _q("Which postposition means 'from' or 'by / with (an instrument)'?", ["में", "पर", "से", "ने"], 2, "Medium", "'से' means 'from' (दिल्ली से) or 'with/by' (कलम से)."),
        ])

        # =====================================================
        # 4. MARATHI (मराठी)
        # =====================================================
        mr_subj = _get_or_create_subject(db, studio_cls.id, "Marathi (मराठी)", "mr", "Beginner (A1)")

        mr_vocab_ch = _get_or_create_chapter(db, mr_subj.id, "Daily Words & Relations (दैनिक शब्दसंग्रह)", "VOCABULARY")
        _seed_words(db, mr_vocab_ch.id, [
            {"word": "पाणी", "transliteration": "paani", "meaning_en": "water", "part_of_speech": "noun", "gender_or_article": "नपुंसकलिंग (N)", "example_sentence": "मला थोडे पाणी द्या.", "example_transliteration": "Malaa thode paani dyaa.", "example_translation": "Please give me some water.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "पुस्तक", "transliteration": "pustak", "meaning_en": "book", "part_of_speech": "noun", "gender_or_article": "नपुंसकलिंग (N)", "plural_form": "पुस्तके (pustake)", "example_sentence": "हे माझे आवडते पुस्तक आहे.", "example_transliteration": "He maajhe aavadte pustak aahe.", "example_translation": "This is my favorite book.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "शाळा", "transliteration": "shaalaa", "meaning_en": "school", "part_of_speech": "noun", "gender_or_article": "स्त्रीलिंग (F)", "plural_form": "शाळा (shaalaa)", "example_sentence": "माझी शाळा घरापासून जवळ आहे.", "example_transliteration": "Maajhee shaalaa gharaapaasoon javal aahe.", "example_translation": "My school is near my house.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "मित्र", "transliteration": "mitra", "meaning_en": "friend", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "कबीर माझा चांगला मित्र आहे.", "example_transliteration": "Kabeer maajhaa chaanglaa mitra aahe.", "example_translation": "Kabir is my good friend.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "आई", "transliteration": "aaee", "meaning_en": "mother", "part_of_speech": "noun", "gender_or_article": "स्त्रीलिंग (F)", "example_sentence": "आई रोज गोष्ट सांगते.", "example_transliteration": "Aaee roj goshta saangte.", "example_translation": "Mother tells a story every day.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "बाबा", "transliteration": "baabaa", "meaning_en": "father", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "बाबा सकाळी कामावर जातात.", "example_transliteration": "Baabaa sakaalee kaamaavar jaataat.", "example_translation": "Father goes to work in the morning.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "झाड", "transliteration": "jhaad", "meaning_en": "tree", "part_of_speech": "noun", "gender_or_article": "नपुंसकलिंग (N)", "plural_form": "झाडे (jhaade)", "example_sentence": "अंगणात मोठे आंब्याचे झाड आहे.", "example_transliteration": "Anganaat mothe aambyaache jhaad aahe.", "example_translation": "There is a big mango tree in the courtyard.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "सूर्य", "transliteration": "soorya", "meaning_en": "sun", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "सूर्य पूर्वेला उगवतो.", "example_transliteration": "Soorya poorvelaa ugavto.", "example_translation": "The sun rises in the east.", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "नमस्कार", "transliteration": "namaskaar", "meaning_en": "hello / respectful greeting", "part_of_speech": "phrase", "example_sentence": "नमस्कार, तुम्ही कसे आहात?", "example_transliteration": "Namaskaar, tumhee kase aahaat?", "example_translation": "Hello, how are you?", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "धन्यवाद", "transliteration": "dhanyavaad", "meaning_en": "thank you", "part_of_speech": "phrase", "example_sentence": "मदतीबद्दल खूप धन्यवाद!", "example_transliteration": "Madateebaddal khoop dhanyavaad!", "example_translation": "Thank you very much for your help!", "audio_lang": "mr-IN", "difficulty": "Easy"},
            {"word": "वाचणे", "transliteration": "vaachane", "meaning_en": "to read", "part_of_speech": "verb", "example_sentence": "मला मराठी गोष्टी वाचायला आवडतात.", "example_transliteration": "Malaa Maraathee goshtee vaachaaylaa aavadtat.", "example_translation": "I like reading Marathi stories.", "audio_lang": "mr-IN", "difficulty": "Medium"},
            {"word": "डोंगर", "transliteration": "dongar", "meaning_en": "hill / mountain", "part_of_speech": "noun", "gender_or_article": "पुल्लिंग (M)", "example_sentence": "गावाजवळ एक उंच डोंगर आहे.", "example_transliteration": "Gaavaajaval ek unch dongar aahe.", "example_translation": "There is a tall hill near the village.", "audio_lang": "mr-IN", "difficulty": "Medium"},
        ])
        _seed_questions(db, mr_vocab_ch.id, [
            _q("What does the Marathi word 'शाळा' (shaalaa) mean?", ["Home", "School", "Market", "River"], 1, "Easy", "'शाळा' (shaalaa) means 'school'.", metadata={"transliteration": "shaalaa", "audio_text": "शाळा", "audio_lang": "mr-IN"}),
            _q("Which Marathi word means 'tree'?", ["पाणी (paani)", "डोंगर (dongar)", "झाड (jhaad)", "मित्र (mitra)"], 2, "Easy", "'झाड' (jhaad) means 'tree'."),
            _q("What is the English meaning of 'आई' (aaee)?", ["Sister", "Aunt", "Mother", "Grandmother"], 2, "Easy", "'आई' means 'mother'."),
            _q("Which Marathi word means 'book'?", ["पुस्तक (pustak)", "कागद (kaagad)", "पेन (pen)", "दप्तर (daptar)"], 0, "Easy", "'पुस्तक' (pustak) means 'book'."),
            _q("What does the verb 'वाचणे' (vaachane) mean?", ["to write", "to read", "to sing", "to walk"], 1, "Medium", "'वाचणे' means 'to read'."),
            _q("What is the plural of 'झाड' (jhaad - tree)?", ["झाडा", "झाडे", "झाडी", "झाड्या"], 1, "Medium", "Neuter consonant-ending nouns like 'झाड' add '-ए' → 'झाडे'."),
            _q("What does 'डोंगर' (dongar) mean?", ["River", "Forest", "Hill / Mountain", "Field"], 2, "Medium", "'डोंगर' means 'hill' or 'mountain'."),
            _q("Arrange the Marathi words to say 'I read a book.' (मी पुस्तक वाचतो.):", ["पुस्तक", "मी", "वाचतो."], 0, "Medium", "Marathi uses Subject–Object–Verb order: 'मी पुस्तक वाचतो.'", q_type="SENTENCE_ORDER", correct_answer="मी पुस्तक वाचतो.", metadata={"word_tiles": ["पुस्तक", "मी", "वाचतो."], "transliteration": "Mee pustak vaachto."}),
            _q("What does 'मित्र' (mitra) mean?", ["Teacher", "Friend", "Brother", "Student"], 1, "Easy", "'मित्र' means 'friend'."),
            _q("How do you greet someone respectfully in Marathi?", ["नमस्कार (namaskaar)", "झोप (jhop)", "थांब (thaamb)", "चाल (chaal)"], 0, "Easy", "'नमस्कार' is a polite greeting meaning 'hello'."),
        ])

        mr_gram_lesson = {
            "title": "लिंग, वचन आणि काळ (Gender, Number & Tenses)",
            "summary": "Unlike Hindi, Marathi has THREE grammatical genders: Masculine (पुल्लिंग - तो), Feminine (स्त्रीलिंग - ती), and Neuter (नपुंसकलिंग - ते). Demonstrative pronouns (तो/ती/ते) are the easiest way to test a noun's gender!",
            "rules": [
                {"heading": "Three Genders: तो, ती, ते", "detail": "पुल्लिंग uses 'तो' (तो मुलगा, तो डोंगर). स्त्रीलिंग uses 'ती' (ती मुलगी, ती शाळा). नपुंसकलिंग uses 'ते' (ते पुस्तक, ते झाड, ते पाणी)."},
                {"heading": "वचन (Singular → Plural)", "detail": "Masculine '-आ' changes to '-ए' (मुलगा → मुले). Neuter consonant nouns add '-ए' (झाड → झाडे, पुस्तक → पुस्तके). Feminine '-आ' stays '-आ' or adds '-ई' depending on noun."},
                {"heading": "काळ (Tenses) with 'मी' (I)", "detail": "Present: मी वाचतो / वाचते. Past: मी वाचले. Future: मी वाचेन."},
            ],
            "tables": [
                {
                    "title": "Marathi 3-Gender Test (तो / ती / ते)",
                    "headers": ["Gender", "Pointer Word", "Examples"],
                    "rows": [
                        ["पुल्लिंग (Masculine)", "तो (to)", "तो मुलगा, तो सूर्य, तो डोंगर"],
                        ["स्त्रीलिंग (Feminine)", "ती (tee)", "ती मुलगी, ती शाळा, ती आई"],
                        ["नपुंसकलिंग (Neuter)", "ते (te)", "ते पुस्तक, ते झाड, ते पाणी"],
                    ],
                }
            ],
            "examples": [
                {"sentence": "ते पुस्तक टेबलावर आहे.", "transliteration": "Te pustak teblaavar aahe.", "translation": "That book is on the table. (Neuter: ते)"},
                {"sentence": "मुलगी गाणे गाते.", "transliteration": "Mulgee gaane gaate.", "translation": "The girl sings a song."},
                {"sentence": "उद्या आपण शाळेत जाऊ.", "transliteration": "Udyaa aapan shaalet jaaoo.", "translation": "Tomorrow we will go to school."},
            ],
            "tips": [
                "To remember a Marathi noun's gender, ask: should I say 'तो', 'ती', or 'ते' before it?",
                "Notice how Marathi joins case endings directly to the word (शाळा + त = शाळेत 'in school', टेबल + वर = टेबलावर 'on the table').",
            ],
        }
        mr_gram_ch = _get_or_create_chapter(db, mr_subj.id, "लिंग, वचन आणि काळ (Gender, Number & Tenses)", "GRAMMAR", mr_gram_lesson)
        _seed_questions(db, mr_gram_ch.id, [
            _q("How many grammatical genders does Marathi have?", ["Two", "Three (पुल्लिंग, स्त्रीलिंग, नपुंसकलिंग)", "One", "Four"], 1, "Easy", "Marathi has three genders: Masculine (तो), Feminine (ती), and Neuter (ते)."),
            _q("Which pointer word matches 'पुस्तक' (book)?", ["तो पुस्तक", "ती पुस्तक", "ते पुस्तक", "त्या पुस्तक"], 2, "Easy", "'पुस्तक' is neuter (नपुंसकलिंग), so it takes 'ते' → 'ते पुस्तक'.", q_type="FILL_BLANK"),
            _q("What is the plural of 'मुलगा' (mulgaa - boy)?", ["मुलगे", "मुले", "मुलग्या", "मुली"], 1, "Medium", "The plural of 'मुलगा' is 'मुले' (mule)."),
            _q("Which pointer word matches 'शाळा' (school)?", ["तो शाळा", "ती शाळा", "ते शाळा", "त्या शाळा"], 1, "Easy", "'शाळा' is feminine (स्त्रीलिंग), so we say 'ती शाळा'."),
            _q("Choose the correct present-tense verb for a girl: 'मी रोज अभ्यास ___.'", ["करतो (karto)", "करते (karte)", "करतात (kartaat)", "केला (kelaa)"], 1, "Easy", "A female speaker uses '-ते' ending: 'मी रोज अभ्यास करते.'", q_type="FILL_BLANK"),
            _q("Which tense is shown in: 'काल आम्ही सिनेमा पाहिला.' (Yesterday we watched a movie.)?", ["वर्तमानकाळ (Present)", "भूतकाळ (Past)", "भविष्यकाळ (Future)", "None"], 1, "Medium", "'काल' (yesterday) and 'पाहिला' indicate Past Tense (भूतकाळ)."),
            _q("What is the plural of 'पुस्तक' (pustak)?", ["पुस्तका", "पुस्तके", "पुस्तकी", "पुस्तक्या"], 1, "Easy", "Neuter consonant-ending nouns add '-ए': पुस्तक → पुस्तके."),
            _q("Arrange the words to say 'That tree is tall.' (ते झाड उंच आहे.):", ["उंच", "झाड", "आहे.", "ते"], 0, "Medium", "Neuter pointer 'ते' + noun 'झाड' + adjective 'उंच' + verb 'आहे.'", q_type="SENTENCE_ORDER", correct_answer="ते झाड उंच आहे.", metadata={"word_tiles": ["उंच", "झाड", "आहे.", "ते"], "transliteration": "Te jhaad unch aahe."}),
            _q("What does 'टेबलावर' (teblaavar) mean?", ["Under the table", "On the table", "Near the table", "Behind the table"], 1, "Medium", "The suffix '-वर' means 'on / upon', so 'टेबलावर' = 'on the table'."),
            _q("Identify the tense of: 'उद्या पाऊस पडेल.' (Tomorrow it will rain.)", ["वर्तमानकाळ (Present)", "भूतकाळ (Past)", "भविष्यकाळ (Future)", "आज्ञार्थ"], 2, "Hard", "'उद्या' (tomorrow) and '-एल' ending ('पडेल') mark Future Tense (भविष्यकाळ)."),
        ])

        print("Successfully seeded Language Studio (English, German, Hindi, Marathi)!")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_language_curriculum()
