# TravelSnap AI 🌍✨

An intelligent AI-powered travel photo generator that creates personalized travel check-in photos by combining user portraits with destination backgrounds using Google's Gemini 2.5 Flash Image model.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![React](https://img.shields.io/badge/react-18.2-blue.svg)
![FastAPI](https://img.shields.io/badge/fastapi-0.104+-green.svg)

## 🌟 Features

- 🔐 **Secure Authentication**: Google OAuth 2.0 integration
- 📍 **Location Management**: Search and save places with Google Maps API
- 📸 **Photo Upload**: Upload personal photos for generation
- 🎨 **AI Image Generation**: Powered by Gemini 2.5 Flash Image (Nano Banana)
- 🎯 **Keyword Customization**: Weather, mood, and outfit options (27 combinations)
- 🖼️ **Gallery Management**: Organize generated photos by place
- 🌆 **Smart Grouping**: Auto-organize places by city
- 📦 **Photo Sets**: Batch processing support
- ⚡ **Caching System**: Optimized API responses

## 🚀 Tech Stack

### Backend
- **Framework**: FastAPI
- **ORM**: SQLAlchemy
- **Authentication**: JWT + Google OAuth 2.0
- **AI**: Google Gemini 2.5 Flash Image
- **APIs**: Google Maps Places API
- **Database**: SQLite (PostgreSQL ready)

### Frontend
- **Framework**: React 18 with TypeScript
- **Build Tool**: Vite
- **Styling**: Tailwind CSS
- **Routing**: React Router
- **HTTP Client**: Axios

## 📋 Prerequisites

- Python 3.9+
- Node.js 18+
- Google Cloud Platform account
- Google AI Studio account

## 🔧 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/travelsnap-ai.git
cd travelsnap-ai
```

### 2. Backend Setup

```bash
cd backend

# Using UV (recommended)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv sync

# Or using pip
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys
```

### 3. Frontend Setup

```bash
cd frontend
npm install

# Optional: Configure frontend environment
cp .env.example .env
# Edit if needed (defaults to http://localhost:8000)
```

## 🔑 Environment Configuration

### Required API Keys

1. **Google AI Studio API**
   - Visit: https://aistudio.google.com/app/apikey
   - Create a new API key

2. **Google OAuth 2.0**
   - Visit: https://console.cloud.google.com/apis/credentials
   - Create OAuth 2.0 credentials
   - Add authorized redirect URI: `http://localhost:8000/api/auth/google/callback`

3. **Google Maps API**
   - Visit: https://console.cloud.google.com/google/maps-apis
   - Enable Places API
   - Create an API key

4. **JWT Secret**
   ```bash
   # Generate a secure secret key
   openssl rand -hex 32
   ```

### Configure `.env` files

Edit `backend/.env` with your API keys (see `backend/.env.example` for template)

## 🎯 Running the Application

### Start Backend

```bash
cd backend

# Using UV
uv run uvicorn app.main:app --reload

# Or with standard Python
source venv/bin/activate
uvicorn app.main:app --reload
```

Backend will be available at: http://localhost:8000

### Start Frontend

```bash
cd frontend
npm run dev
```

Frontend will be available at: http://localhost:5173

## 📖 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🏗️ Project Structure

```
travelsnap-ai/
├── backend/
│   ├── app/
│   │   ├── main.py           # FastAPI entry point
│   │   ├── config.py         # Configuration management
│   │   ├── models.py         # Database models
│   │   ├── database.py       # Database connection
│   │   ├── routers/          # API endpoints
│   │   ├── services/         # Business logic
│   │   └── utils/            # Utility functions
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API calls
│   │   ├── contexts/         # React contexts
│   │   └── App.tsx
│   ├── package.json
│   └── .env.example
└── README.md
```

## 🎨 Key Features in Detail

### AI Image Generation
- **Two-Step Process**: First generates scene, then merges with user photo
- **Face Preservation**: Maintains facial features and hairstyle
- **Natural Integration**: Seamless blending with backgrounds
- **Customizable Keywords**: 
  - Weather: Sunny, Cloudy, Rainy, Snowy, Foggy, Sunrise, Sunset, Night
  - Mood: Happy, Excited, Relaxed, Romantic, Mysterious, Majestic, Energetic, Peaceful, Adventurous
  - Outfit: Casual, Formal, Sportswear, Summer, Winter, Ethnic, Qipao, Evening Dress, Outdoor

### Place Management
- Search places with Google Maps
- Auto-extract city from addresses
- Upload custom place photos
- Group places by city

### Gallery Features
- View all generated images
- Group by place
- Download images
- View generation metadata

## 🚀 Deployment

### Backend (Recommended Platforms)
- Google Cloud Run
- AWS Lambda
- Railway
- Render

### Frontend (Recommended Platforms)
- Vercel
- Netlify
- Cloudflare Pages

### Database Migration
For production, migrate to PostgreSQL:
```bash
# Update DATABASE_URL in .env
DATABASE_URL=postgresql://user:password@localhost/dbname
```

## 🔒 Security Considerations

- Never commit `.env` files
- Use HTTPS in production
- Rotate API keys regularly
- Implement rate limiting
- Set up monitoring and logging

## 📝 License

MIT License - see LICENSE file for details

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Contact

For questions or support, please open an issue on GitHub.

## 🙏 Acknowledgments

- Google Gemini AI for image generation
- Google Maps API for location services
- FastAPI and React communities

---

**Note**: This is a portfolio/demonstration project. For production use, additional security measures and optimizations are recommended.

