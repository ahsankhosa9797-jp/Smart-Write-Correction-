# SmartWrite chalane ka tareeqa

## Pehle install karein
1. Python 3.11 ya 3.12 (install ke waqt "Add Python to PATH" tick karein)
2. Java 17 ya us se naya (LanguageTool ke liye), maslan Temurin JDK
3. VS Code (optional)

## Commands (smartwrite folder ke andar CMD kholein)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python -m spacy download en_core_web_sm
    python app.py

Mac/Linux par activate: source venv/bin/activate

Browser mein kholein: http://127.0.0.1:5000
Pehli dafa check karte waqt LanguageTool download hota hai (internet chahiye).

## Files
- app.py: Flask backend aur routes
- checker.py: errors detect aur classify karna (LanguageTool + spaCy)
- docx_utils.py: .docx parhna aur banana
- templates/index.html: page
- static/css/style.css: design
- static/js/script.js: backend se connection, accept/reject, apply, download

## Connection
- POST /api/analyze: text jata hai, errors wapas aate hain
- POST /api/upload: .docx jati hai, text wapas aata hai
- POST /api/download: corrected paragraphs jate hain, .docx wapas aati hai

## Test
    The students was working on there project.
Expected: The students were working on their project.

## Had (limitations)
- Fragment aur run-on detection basic rules par hai, har case nahi pakray ga.
- Download hone wali file mein paragraph order same rehta hai, lekin original formatting (bold, images, table layout) nahi aati.
