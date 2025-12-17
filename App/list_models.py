import google.generativeai as genai
import os

# Configure API
GEMINI_API_KEY = 'AIzaSyBgt-M4o1CuPM-SAvU40hvqzpmioG4hgmY'
genai.configure(api_key=GEMINI_API_KEY)

print("Available Gemini Models:")
print("=" * 60)

for model in genai.list_models():
    print(f"\nModel Name: {model.name}")
    print(f"Display Name: {model.display_name}")
    print(f"Supported Methods: {model.supported_generation_methods}")
    print("-" * 60)
