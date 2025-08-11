from flask import Flask, request, jsonify, render_template, send_from_directory
from werkzeug.utils import secure_filename
from gtts import gTTS
import os
import fitz  # PyMuPDF for PDF text extraction
from googletrans import Translator  # Import Google Translate API

app = Flask(__name__)

# Set up directories for uploads and audio
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['AUDIO_FOLDER'] = 'static/audio'
app.config['ALLOWED_EXTENSIONS'] = {'pdf'}

# Create folders if they don't exist
os.makedirs(app.config['AUDIO_FOLDER'], exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Helper function to check allowed file type
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Function to extract text from PDF
def extract_text_from_pdf(pdf_path):
    try:
        text = ""
        doc = fitz.open(pdf_path)  # Open the PDF file
        for page_num in range(doc.page_count):  # Iterate through all pages
            page = doc.load_page(page_num)  # Load page
            text += page.get_text()  # Extract text from the page
        return text
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
        return None

# Route to display the homepage
@app.route('/')
def home():
    return render_template('index.html')

# Route to handle the conversion
@app.route('/convert', methods=['POST'])
def convert():
    try:
        # Get the selected language and uploaded PDF files
        language = request.form.get('language')
        files = request.files.getlist('pdfs')

        if not files:
            return jsonify({'error': 'No files selected'}), 400

        audio_urls = []

        # Define language mappings for gTTS
        language_mapping = {
            'en': 'en',           # English
            'hi': 'hi',           # Hindi
            'ta': 'ta',           # Tamil
            'ml': 'ml',           # Malayalam
            'te': 'te',           # Telugu
            'kn': 'kn'            # Kannada
        }

        # Initialize the Google Translator
        translator = Translator()

        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)

                # Extract text from the PDF
                text = extract_text_from_pdf(filepath)
                if not text:
                    return jsonify({'error': f"Could not extract text from {filename}."}), 500

                # Check if language is supported
                if language not in language_mapping:
                    return jsonify({'error': 'Unsupported language'}), 400

                # Translate the text to the selected language if necessary
                if language != 'en':  # If not already in English, translate it
                    translated = translator.translate(text, src='en', dest=language)
                    text = translated.text

                # Use gTTS for text-to-speech conversion
                tts = gTTS(text, lang=language_mapping[language])

                # Save the audio file
                audio_filename = f"{filename.split('.')[0]}.mp3"
                audio_filepath = os.path.join(app.config['AUDIO_FOLDER'], audio_filename)
                tts.save(audio_filepath)

                # Generate URL for the saved audio
                audio_urls.append(f"/static/audio/{audio_filename}")
            else:
                return jsonify({'error': 'Invalid file type. Only PDFs are allowed'}), 400

        return jsonify({'audio_url': audio_urls[0]})  # Return first audio URL (for simplicity)

    except Exception as e:
        print(f"Error during conversion: {e}")  # Print the exception to console for debugging
        return jsonify({'error': 'An error occurred during the conversion process'}), 500

# Route to serve the audio file
@app.route('/static/audio/<filename>')
def send_audio(filename):
    return send_from_directory(app.config['AUDIO_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)
