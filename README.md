# HFT Trading System

A comprehensive High-Frequency Trading (HFT) system with institutional-grade performance and professional interface design.

## 🚀 Features

### Complete Trading Suite
- **Real-time Market Data Processing** - Sub-millisecond tick data handling
- **Advanced Backtesting Engine** - Historical strategy validation with comprehensive metrics
- **Genetic Algorithm Optimization** - Multi-objective parameter tuning
- **Live Trading Interface** - Real-time order management and position monitoring
- **Risk Management Console** - Comprehensive risk controls and monitoring
- **Performance Analytics** - Detailed latency and throughput analysis

### Professional Interface
- **Institutional-Grade Design** - Professional trading interface with dark/light themes
- **Real-time Animations** - 60fps GSAP animations for smooth data visualization
- **Responsive Design** - Optimized for desktop workstations and mobile devices
- **Accessibility Compliant** - WCAG 2.1 AA standards

### Technical Excellence
- **100% Feature Parity** - Complete frontend-backend integration
- **TypeScript Coverage** - Full type safety with strict checking
- **Real-time Communication** - WebSocket streaming with 11 message types
- **Production Ready** - Comprehensive error handling, logging, and monitoring

## 🏗️ Architecture

### Frontend Stack
- **Next.js 14** with App Router
- **TypeScript** with strict type checking
- **Tailwind CSS + Radix UI** for styling
- **GSAP** for high-performance animations
- **Zustand** for state management
- **React Query** for server state
- **Socket.IO** for real-time communication

### Backend Stack
- **FastAPI** with async/await support
- **Python 3.11+** with type hints
- **PostgreSQL** with SQLAlchemy ORM
- **WebSocket** support with Socket.IO
- **JWT** authentication
- **Pydantic** validation

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis (optional, for caching)

### Development Setup

1. **Clone and setup environment**
```bash
git clone <repository-url>
cd trading-platform
cp .env.example .env
# Edit .env with your configuration
```

2. **Backend Setup**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

3. **Frontend Setup**
```bash
cd frontend
npm install
npm run dev
```

4. **Database Setup**
```bash
# Create PostgreSQL database
createdb trading_platform
# Run migrations
cd backend && alembic upgrade head
```

### Using Docker (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 📁 Project Structure

```
trading-platform/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core configuration
│   │   ├── db/             # Database models
│   │   ├── services/       # Business logic
│   │   └── websocket/      # WebSocket handlers
│   ├── alembic/            # Database migrations
│   ├── tests/              # Backend tests
│   └── requirements.txt
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/           # App router pages
│   │   ├── components/    # React components
│   │   ├── hooks/         # Custom hooks
│   │   ├── lib/           # Utilities
│   │   └── types/         # TypeScript types
│   ├── public/            # Static assets
│   └── package.json
├── docs/                  # Documentation
├── docker-compose.yml     # Development environment
└── .env.example          # Environment template
```

## 🔧 Configuration

### Environment Variables

Create `.env` file in the root directory:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/trading_platform

# Delta Exchange API
DELTA_API_KEY=your_api_key
DELTA_API_SECRET=your_api_secret
DELTA_BASE_URL=https://api.delta.exchange
DELTA_WS_URL=wss://socket.delta.exchange

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=30

# Redis (optional)
REDIS_URL=redis://localhost:6379

# Environment
ENVIRONMENT=development
DEBUG=true
```

## 📊 API Documentation

Once the backend is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🧪 Testing

### Backend Tests
```bash
cd backend
pytest tests/ -v
```

### Frontend Tests
```bash
cd frontend
npm test
```

## 🚀 Deployment

### Production Build
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Frontend
cd frontend
npm run build
npm start
```

### Docker Production
```bash
docker-compose -f docker-compose.prod.yml up -d
```

## 📈 Monitoring & Logging

- **Backend Logs**: `backend/logs/`
- **Application Metrics**: Available at `/metrics` endpoint
- **Health Check**: Available at `/health` endpoint

## 🔐 Security

- JWT-based authentication
- API rate limiting
- Input validation with Pydantic
- CORS protection
- Environment-based secrets management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## ⚠️ Disclaimer

This software is for educational and personal use only. Trading involves substantial risk of loss. Use at your own risk.