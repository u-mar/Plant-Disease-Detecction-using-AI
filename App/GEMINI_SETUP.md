# CultiKure - Gemini API Setup Guide

## Quick Setup

### 1. Install Dependencies
```powershell
pip install google-generativeai
```

### 2. Set Your Gemini API Key

**Option A: Direct in code (Quick test)**
Open `app.py` and replace this line:
```python
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'YOUR_API_KEY_HERE')
```
With:
```python
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'paste-your-actual-api-key-here')
```

**Option B: Environment Variable (Recommended)**
```powershell
$env:GEMINI_API_KEY="your-actual-api-key-here"
python app.py
```

**Option C: Create .env file**
1. Copy `.env.example` to `.env`
2. Add your API key to `.env`
3. Install python-dotenv: `pip install python-dotenv`

### 3. Run the Application
```powershell
cd App
python app.py
```

Visit: http://127.0.0.1:5000

## Get Your Gemini API Key

1. Go to: https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key and use it in your app

## How It Works

The app now uses Gemini's vision capabilities to:
- Analyze plant leaf images
- Identify diseases automatically
- Match results to your disease database
- Provide treatment recommendations

No more PyTorch model needed - Gemini handles all the AI processing!
