import os
from flask import Flask, render_template, request, redirect, url_for
import mysql.connector
import PyPDF2
import google.generativeai as genai
from dotenv import load_dotenv

# 1. Load the secret passwords from the .env file!
load_dotenv()

# 2. Setup Flask
app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')

# 3. Configure the AI Brain (Gemini) using the hidden environment variable
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel('gemini-2.5-flash')

# 4. Database Connection Function using the hidden environment variable
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password=os.getenv("DB_PASSWORD"),
        database="SmartStudyDB"
    )

# 5. The Login Screen Logic
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Student WHERE email = %s AND password = %s", (email, password))
        user = cursor.fetchone()
        db.close()
        if user:
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html')
    return render_template('login.html')

# 6. The Registration Screen Logic
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        new_email = request.form['email']
        new_password = request.form['password']
        db = get_db_connection()
        cursor = db.cursor()
        try:
            cursor.execute("INSERT INTO Student (email, password) VALUES (%s, %s)", (new_email, new_password))
            db.commit()
            db.close()
            return redirect(url_for('login'))
        except mysql.connector.Error as err:
            db.close()
            return render_template('register.html')
    return render_template('register.html')

# 7. The Dashboard View Route
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# 8. The File Upload & AI Generation Logic
@app.route('/upload', methods=['POST'])
def upload_file():
    if 'pdf_file' not in request.files:
        return "No file uploaded", 400
    
    file = request.files['pdf_file']
    
    # Create the uploads folder if it doesn't exist
    if not os.path.exists('uploads'):
        os.makedirs('uploads')
        
    filepath = os.path.join('uploads', file.filename)
    file.save(filepath)

    extracted_text = ""
    try:
        with open(filepath, 'rb') as pdf_file_obj:
            pdf_reader = PyPDF2.PdfReader(pdf_file_obj)
            num_pages_to_read = min(len(pdf_reader.pages), 3)
            for page_num in range(num_pages_to_read):
                page = pdf_reader.pages[page_num]
                extracted_text += page.extract_text()
                
        print("SUCCESS: Text Extracted. Sending to AI...")
        
        ai_prompt = f"You are a helpful university tutor. Summarize the following course material into 4 to 5 clear, concise bullet points so a student can easily study them. Do not use markdown asterisks. Here is the text: {extracted_text}"
        response = model.generate_content(ai_prompt)
        final_summary = response.text
        
        print("SUCCESS: AI Summary Generated!")
        return render_template('dashboard.html', ai_summary=final_summary)

    except Exception as e:
        return f"Error processing file or generating AI summary: {e}", 500

# 9. Start the Server
if __name__ == '__main__':
    print("Starting Smart Study AI Server...")
    app.run(debug=True)
