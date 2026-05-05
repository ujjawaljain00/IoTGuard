# IoTGuard Architecture Graphs

Here is a visual breakdown of the IoTGuard system architecture, database schema, and operational workflows.

## 1. System Architecture & Data Flow

This diagram illustrates how the frontend client interacts with the FastAPI backend, and how the API delegates tasks to various internal services and external binaries/servers (Nmap, Ollama).

```mermaid
graph TD
    %% Nodes
    Client[Web Client]
    API[main.py: FastAPI Engine]
    
    subgraph Services [Internal Services]
        Scanner[scanner.py]
        NetUtils[network_utils.py]
        MLEngine[ml_engine.py]
        LLMAgents[llm_agents.py]
    end
    
    subgraph Storage [Data Storage]
        DB[(SQLite: iotguard.db)]
        IFModel[(isolation_forest.joblib)]
        IPConfig[ip.json]
    end
    
    subgraph External [External Processes]
        Nmap([Nmap Binary])
        Ollama([Ollama Local Server])
    end

    %% Flow
    Client <-->|REST & WebSockets| API
    
    API -->|Auto-detect IP| NetUtils
    NetUtils --> IPConfig
    
    API -->|Trigger Scan| Scanner
    Scanner <--> Nmap
    Scanner -->|Upsert Devices| DB
    
    API -->|Score / Train| MLEngine
    MLEngine <--> IFModel
    MLEngine -->|Write Anomalies| DB
    
    API -->|Analyze| LLMAgents
    LLMAgents <-->|Generate Chains| Ollama
    LLMAgents -->|Write Reports| DB
```

## 2. Database Entity-Relationship (ER) Diagram

A representation of the `models.py` schema, showing how devices link to their respective anomaly events and security reports via one-to-many relationships.

```mermaid
erDiagram
    Device ||--o{ AnomalyEvent : "generates"
    Device ||--o{ Report : "analyzed in"
    
    Device {
        int id PK
        string ip_address "Unique"
        string mac_address
        string hostname
        string os_fingerprint
        text open_ports "JSON array"
        datetime discovered_at
        datetime last_seen_at
    }
    
    AnomalyEvent {
        int id PK
        int device_id FK
        float anomaly_score
        text description
        datetime detected_at
        boolean acknowledged
    }
    
    Report {
        int id PK
        int device_id FK
        float anomaly_score
        boolean is_anomalous
        text attacker_chain "LLM output"
        text defender_mitigation "LLM output"
        datetime generated_at
        string llm_attacker_model
        string llm_defender_model
    }
```

## 3. Two-Brain LLM Analysis Pipeline

A sequence diagram outlining the strict, sequential execution of the dual LLM agents. This highlights the memory safety mechanism (`keep_alive=0`) which prevents VRAM exhaustion by ensuring models are unloaded after their generation step.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant API as main.py (FastAPI)
    participant ML as ml_engine.py
    participant Red as Attacker Agent<br/>(qwen2.5-coder)
    participant Blue as Defender Agent<br/>(qwen2.5:3b)
    participant DB as SQLite
    
    User->>API: POST /api/analyze/{device_id}
    API->>DB: Fetch Device Context
    
    API->>ML: predict(device)
    ML-->>API: anomaly_score, is_anomalous
    
    rect rgb(255, 230, 230)
        Note right of API: Step 1: Red-Team Attack Generation
        API->>Red: Prompt w/ Device Context (keep_alive=0)
        Note over Red: Loaded to VRAM -> Generates -> Unloaded
        Red-->>API: Attack Chain Narrative
    end
    
    rect rgb(230, 240, 255)
        Note right of API: Step 2: Blue-Team Defense Generation
        API->>Blue: Prompt w/ Context + Attack Chain (keep_alive=0)
        Note over Blue: Loaded to VRAM -> Generates -> Unloaded
        Blue-->>API: Mitigation Plan
    end
    
    API->>DB: Save Report (Attacker + Defender output)
    API-->>User: Return AnalyzeResponse JSON
```

## 4. Scan Workflow

How the system handles network discovery.

```mermaid
stateDiagram-v2
    [*] --> DetermineNetwork
    
    DetermineNetwork --> UseProvidedCIDR: User Input
    DetermineNetwork --> AutoDetectCIDR: No Input
    
    AutoDetectCIDR --> WriteIPJson: Persist config
    UseProvidedCIDR --> ExecuteNmap
    WriteIPJson --> ExecuteNmap
    
    ExecuteNmap --> ParseRawData
    
    ParseRawData --> UpsertDB
    
    UpsertDB --> BroadcastWS: Send Device Count/Alerts
    BroadcastWS --> [*]
```
