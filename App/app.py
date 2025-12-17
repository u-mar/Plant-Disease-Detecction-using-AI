import os
from flask import Flask, redirect, render_template, request, jsonify, session, flash, url_for
from PIL import Image
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import json
import google.generativeai as genai
import re
import time

disease_info = pd.read_csv('disease_info.csv' , encoding='cp1252')
supplement_info = pd.read_csv('supplement_info.csv',encoding='cp1252')

# Configure Gemini API with dynamic model detection
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY', 'AIzaSyBgt-M4o1CuPM-SAvU40hvqzpmioG4hgmY')
genai.configure(api_key=GEMINI_API_KEY)

def get_best_gemini_model():
    """Dynamically select the best available Gemini model that supports vision."""

    preferred_models = [
        'gemini-2.5-flash',
        'gemini-2.0-flash-exp', 
        'gemini-exp-1206',
        'gemini-2.0-flash-thinking-exp-1219',
        'gemini-exp-1121',
        'gemini-1.5-flash',
        'gemini-1.5-flash-latest',
        'gemini-1.5-pro',
        'gemini-1.5-pro-latest',
        'gemini-pro-vision'
    ]
    
    try:
        # Get all available models
        available_models = list(genai.list_models())
        
        # Find models that support generateContent (vision capability)
        vision_models = [
            model for model in available_models 
            if 'generateContent' in model.supported_generation_methods
        ]
        
        # Try preferred models in order
        for preferred in preferred_models:
            for model in vision_models:
                model_name = model.name.replace('models/', '')
                if model_name == preferred:
                    print(f"✓ Using Gemini model: {model_name}")
                    return model_name
        
        # If no preferred model found, use first available vision model
        if vision_models:
            fallback_model = vision_models[0].name.replace('models/', '')
            print(f"✓ Using fallback Gemini model: {fallback_model}")
            return fallback_model
        
        # Last resort fallback
        print("⚠ No vision models found, using gemini-pro-vision as default")
        return 'gemini-pro-vision'
        
    except Exception as e:
        print(f"⚠ Error detecting models: {e}, using gemini-pro-vision as default")
        return 'gemini-pro-vision'

# Initialize with best available model
selected_model = get_best_gemini_model()
gemini_model = genai.GenerativeModel(selected_model)

# Create disease name mapping for better matching
disease_list = disease_info['disease_name'].tolist()

def predict(image_path):
    """Use Gemini Vision API to analyze plant image and return predicted class index.
    
    This function returns an int (index) so `submit()` can use it to index into the dataframes.
    Includes retry logic with exponential backoff for rate limits.
    """
    max_retries = 3
    base_delay = 2  # Start with 2 seconds
    
    for attempt in range(max_retries):
        try:
            # Open and prepare image
            img = Image.open(image_path).convert('RGB')
            
            # Create prompt for Gemini
            prompt = f"""Analyze this plant leaf image and identify if it's healthy or has a disease.

Available plant diseases in our database:
{chr(10).join([f"{i}. {name}" for i, name in enumerate(disease_list)])}

Instructions:
1. Carefully examine the leaf for signs of disease (spots, discoloration, wilting, etc.)
2. Match it to ONE of the diseases from the list above
3. Respond with ONLY the number (index) of the most likely disease
4. If the plant appears healthy, choose the appropriate "healthy" option from the list

Respond with only the number, nothing else."""

            # Generate response from Gemini with retry
            response = gemini_model.generate_content([prompt, img])
            response_text = response.text.strip()
            
            # Extract number from response
            numbers = re.findall(r'\d+', response_text)
            if numbers:
                predicted_class = int(numbers[0])
                # Ensure it's within valid range
                if 0 <= predicted_class < len(disease_list):
                    return predicted_class
                else:
                    # Default to first entry if out of range
                    print(f"Predicted class {predicted_class} out of range, defaulting to 0")
                    return 0
            else:
                # If no number found, try keyword matching
                response_lower = response_text.lower()
                for idx, disease_name in enumerate(disease_list):
                    if disease_name.lower() in response_lower:
                        return idx
                
                # Default to first entry if no match
                print(f"Could not parse Gemini response: {response_text}, defaulting to 0")
                return 0

        except Exception as e:
            error_str = str(e)
            
            # Check if it's a rate limit error
            if '429' in error_str or 'quota' in error_str.lower() or 'rate limit' in error_str.lower():
                if attempt < max_retries - 1:
                    # Extract retry delay from error if available
                    retry_match = re.search(r'retry in (\d+(?:\.\d+)?)', error_str)
                    if retry_match:
                        wait_time = float(retry_match.group(1)) + 1  # Add 1 second buffer
                    else:
                        wait_time = base_delay * (2 ** attempt)  # Exponential backoff
                    
                    print(f"⚠ Rate limit hit. Retrying in {wait_time:.1f} seconds (attempt {attempt + 1}/{max_retries})...")
                    time.sleep(wait_time)
                    continue
                else:
                    print(f"❌ Rate limit exceeded after {max_retries} attempts. Please wait a few minutes and try again.")
                    print(f"Error: {error_str}")
                    return 0
            else:
                # Non-rate-limit error
                print(f"Gemini prediction error: {e}")
                return 0
    
    # If all retries failed
    return 0

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production-12345'

# Simple user storage (in production, use a database)
USERS_FILE = 'users.json'

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        users = load_users()
        
        if email in users and check_password_hash(users[email]['password'], password):
            session['user'] = email
            session['name'] = users[email]['name']
            return redirect(url_for('home_page'))
        else:
            return redirect(url_for('login_page', error='Invalid email or password'))
    
    return render_template('login.html')

@app.route('/signup', methods=['POST'])
def signup():
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    
    users = load_users()
    
    if email in users:
        return redirect(url_for('login_page', error='Email already registered'))
    
    users[email] = {
        'name': name,
        'password': generate_password_hash(password)
    }
    
    save_users(users)
    return redirect(url_for('login_page', success='Account created successfully! Please login.'))

@app.route('/logout')
def logout():
    session.pop('user', None)
    session.pop('name', None)
    return redirect(url_for('login_page'))

@app.route('/')
@login_required
def home_page():
    return render_template('home.html')

@app.route('/contact')
@login_required
def contact():
    return render_template('contact-us.html')

@app.route('/index')
@login_required
def ai_engine_page():
    return render_template('index.html')
    #comment

@app.route('/mobile-device')
@login_required
def mobile_device_detected_page():
    return render_template('mobile-device.html')

@app.route('/submit', methods=['GET', 'POST'])
@login_required
def submit():
    if request.method == 'POST':
        image = request.files['image']
        filename = image.filename
        
        # Create uploads directory if it doesn't exist
        upload_dir = os.path.join('static', 'uploads')
        os.makedirs(upload_dir, exist_ok=True)
        
        file_path = os.path.join(upload_dir, filename)
        image.save(file_path)
        print(file_path)
        pred = predict(file_path)  # Call the predict function here
        title = disease_info['disease_name'][pred]
        description = disease_info['description'][pred]
        prevent = disease_info['Possible Steps'][pred]
        image_url = disease_info['image_url'][pred]
        supplement_name = supplement_info['supplement name'][pred]
        supplement_image_url = supplement_info['supplement image'][pred]
        supplement_buy_link = supplement_info['buy link'][pred]
        return render_template('submit.html', title=title, desc=description, prevent=prevent,
                               image_url=image_url, pred=pred, sname=supplement_name, simage=supplement_image_url, buy_link=supplement_buy_link)

@app.route('/market', methods=['GET', 'POST'])
@login_required
def market():
    return render_template('market.html', supplement_image=list(supplement_info['supplement image']),
                           supplement_name=list(supplement_info['supplement name']), disease=list(disease_info['disease_name']), buy=list(supplement_info['buy link']))

if __name__ == '__main__':
    app.run(debug=True)
