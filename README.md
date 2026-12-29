
# ReSort AI

An AI-powered waste identification and sorting prototype built with Python and Streamlit.

## About

ReSort AI explores how artificial intelligence can help users identify waste materials and understand how to dispose of them.

Upload an image and the application uses an AI model to analyse the item and provide waste-related guidance.

## Features

- Image-based waste identification
- AI-generated waste analysis
- Waste category classification
- Disposal recommendations
- Correction and analysis history workflow
- Interactive Streamlit interface

## Tech Stack

- Python
- Streamlit
- OpenRouter API
- AI-powered image analysis

## AI Disclosure

ReSort AI uses artificial intelligence to support waste identification and provide disposal guidance.

- AI-powered image analysis is used to identify uploaded waste items and suggest relevant waste categories.
- AI-generated classifications and disposal recommendations may not always be accurate.
- Results should be treated as informational guidance and independently verified where necessary.

AI tools were also used as development aids during the creation of this project. The implementation, project decisions, and final integration were reviewed by the developer.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/yuh24-yaz/ReSort-AI.git
cd ReSort-AI
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure your API key

Create a `.env` file in the project directory:

```env
OPENROUTER_API_KEY=your_api_key_here
```

Never upload your actual API key to GitHub.

### 4. Run the application

```bash
streamlit run app.py
```

## Project Structure

```text
ReSort-AI/
├── app.py
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
└── screenshots/
```

## Future Improvements

- Expand waste identification coverage
- Improve classification reliability
- Add more detailed recycling guidance
- Improve the user interface

## Disclaimer

ReSort AI is an experimental prototype. AI-generated classifications and disposal recommendations should be independently verified.

---

*Built as an exploration of AI, sustainability, and practical applications of technology.*
