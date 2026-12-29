# ResumeGen.AI – Smart Resume Builder

ResumeGen.AI is a web-based resume-building application developed using Python and Django. It helps users create, customize, improve, and download professional resumes through an easy-to-use interface.

The project includes **Resume Architect**, a workspace that brings together resume creation, document upload, professional summary generation, project-description improvement, template selection, and resume preview.

## 🚀 Features

### 1. Resume Builder
- Create a professional resume from scratch.
- Enter personal, educational, and professional details.
- Add skills, projects, work experience, and certifications.
- Edit and manage saved resumes.

### 2. Resume Architect
A dedicated workspace for resume-building tools.

- **Create from Scratch:** Build a resume using personal and career information.
- **Upload Resume:** Upload existing PDF or DOCX resumes for text extraction.
- **Professional Summary Generator:** Generate a structured professional summary using a free, local rule-based generator.
- **Project Description Enhancer:** Organize and improve project descriptions.
- **Resume Templates:** Explore and select resume layouts.
- **Preview and Download:** Preview and download completed resumes.

### 3. ATS Keyword Analysis
- Analyze resume content for relevant job-description keywords.
- Identify potential missing keywords.
- Help improve resume content for applicant tracking systems.

*ATS analysis is a guidance feature and does not guarantee that a resume will pass every employer's screening system.*

### 4. Resume Management
- Save resume information.
- Edit existing resumes.
- View resume history.
- Preview and download resumes.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Django | Web framework |
| HTML5 | Page structure |
| CSS3 | Styling and layout |
| JavaScript | Frontend interactions |
| SQLite | Database |
| PDF/DOCX libraries | Resume text extraction |

## 📁 Project Structure

```text
Resume-Builder-AI/
│
├── accounts/
│   ├── views.py
│   ├── models.py
│   └── urls.py
│
├── ai_assistant/
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── resumes/
│   ├── migrations/
│   ├── templates/
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   └── urls.py
│
├── static/
│
├── templates/
│
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### Step 1: Clone the repository

```bash
git clone https://github.com/estherswetha/Resume-Builder-AI.git
```

### Step 2: Open the project folder

```bash
cd Resume-Builder-AI
```

### Step 3: Create a virtual environment

```bash
py -3.13 -m venv venv
```

### Step 4: Activate the virtual environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Then activate the environment again.

### Step 5: Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 6: Apply database migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### Step 7: Start the development server

```bash
python manage.py runserver
```

Open the application in your browser:

http://127.0.0.1:8000/

## 🔐 Environment Variables

Some optional API-powered functionality may require environment configuration.

Keep API credentials in a local `.env` file. Never upload API keys, passwords, or other secrets to GitHub.

The professional summary generator and project-description formatter are designed to work locally without requiring a paid API.

## 🎯 Project Goal

The goal of ResumeGen.AI is to make professional resume creation easier by providing resume-building tools, document processing, keyword analysis, and customizable resume layouts in one application.

## 🔮 Future Enhancements

- More customizable resume templates.
- Additional career-specific resume suggestions.
- More detailed ATS analysis.
- Resume comparison with job descriptions.
- Additional export formats.
- Improved user dashboard and resume analytics.

## 👩‍💻 Developer

**Esther Swetha**

GitHub: https://github.com/estherswetha

LinkedIn: https://www.linkedin.com/in/esther-swetha-t-263186277/

## ⭐ Support

If you find this project useful, consider giving the repository a star on GitHub!

---

**Built with Python, Django, and a passion for learning and creating useful applications.**