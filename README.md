# UniResolve

**UniResolve** is an AI-powered student grievance understanding and resolution platform.

## Problem Statement
Students often submit grievances in natural English that span multiple campus departments or lack key details needed for resolution. Manual triaging is slow and error-prone.

## Solution Overview
UniResolve analyzes student messages, extracts one or more distinct concerns, recommends the appropriate department (`ACADEMIC`, `EXAMINATION`, or `WELFARE`), asks targeted follow-up questions when details are missing, and routes confirmed tickets through a structured workflow.

## Main Features
- Natural-language grievance understanding (Rule-based + Google Gemini AI with automatic fallback)
- Multi-concern extraction and department routing
- Clarification loop for incomplete or ambiguous complaints
- Role-based backend ticket management and student confirmation workflow

## Technology Stack
- **Frontend:** Web UI (to be integrated)
- **Backend:** Spring Boot (Java)
- **AI Service:** Python, FastAPI, Pydantic, Google GenAI SDK
- **Database:** MySQL

## Project Architecture
1. **Frontend** collects student grievances and displays AI recommendations and follow-up questions.
2. **Backend (Spring Boot)** handles authentication, student consent, ticket creation, and persistence.
3. **AI Service (FastAPI)** performs problem understanding, department routing, and clarification.
4. **Database (MySQL)** stores users, grievances, tickets, and department workflows.

## Folder Structure
```text
UniResolve/
├── frontend/   # Student & admin web interface
├── backend/    # Spring Boot REST API & business logic
├── ai/         # Python FastAPI AI analysis service
├── database/   # SQL schemas & migrations
└── README.md   # Project overview
```

## Setup Instructions
Setup instructions will be added here as each component is integrated into its respective folder.
