# Agentic ITSM Platform

## 1. System Constraints & Context
The platform consists of two decoupled services:
1. `orchestrator_service` (Port 8000): Houses the LangGraph ticket processing engine, the ServiceNow continuous polling background loop, and local Ollama integrations.
2. `enterprise_infra_service` (Port 8001): Simulates Corporate Identity (Active Directory) and Endpoints (MDM).
