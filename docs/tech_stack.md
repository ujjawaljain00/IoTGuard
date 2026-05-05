# IoTGuard Tech Stack Overview

IoTGuard is built on a modern, high-performance stack designed for real-time network security monitoring and autonomous threat analysis.

## 1. Backend Layer (Python Ecosystem)
The backend is a high-performance, asynchronous API and security engine.

- **FastAPI**: The core web framework, providing high-performance REST and WebSocket endpoints using Python 3.11+.
- **Uvicorn**: An ASGI web server implementation for Python.
- **SQLAlchemy (Async)**: An Object Relational Mapper (ORM) that enables asynchronous database interactions via `aiosqlite`.
- **Pydantic v2**: Used for strict data validation and serialization of API request/response payloads.

## 2. Security & Discovery Engine
The system uses industry-standard tools and machine learning for device discovery and anomaly detection.

- **Nmap**: The primary network scanning tool used for host discovery, port fingerprinting, and OS detection.
- **Python-Nmap**: A wrapper library that allows programmatic interaction with Nmap.
- **Scikit-learn (Isolation Forest)**: Used for unsupervised anomaly detection. It builds a baseline of "normal" network behavior and flags outliers.
- **Joblib**: Used for efficient serialization and persistence of the trained ML models.

## 3. AI Dual-Brain Pipeline
Autonomous analysis is handled by a local LLM orchestration layer.

- **Ollama**: A lightweight local LLM server that hosts the models.
- **qwen2.5-coder:7b-instruct-q4_0**: The "Red Team" (Attacker) model, specialized in exploit chain reasoning.
- **qwen2.5:3b**: The "Blue Team" (Defender) model, specialized in mitigation and hardening recommendations.
- **HTTPX**: An async HTTP client used to communicate with the local Ollama API.

## 4. Frontend Layer (React Ecosystem)
The frontend is a reactive, industrial-themed dashboard.

- **React 18**: The UI library for building a component-based dashboard.
- **Vite**: The build tool and development server, providing near-instant HMR.
- **Tailwind CSS 4.0**: The styling engine used to implement the "Cyber Amber" design system using CSS variables and modern utility classes.
- **React Router 6**: Handles client-side navigation between the Dashboard, Devices, Reports, and Architecture pages.
- **Lucide React**: A collection of beautiful, lightweight icons.
- **React Hot Toast**: A lightweight notification library for real-time WebSocket alerts.

## 5. Persistence & Infrastructure
- **SQLite**: A lightweight, file-based database for storing device history, anomaly logs, and AI reports.
- **WebSockets**: Used for low-latency push notifications of new alerts and scan progress.
- **Vite Proxy**: Configured to route `/api` and `/ws` traffic seamlessly from the dev server to the backend during development.
