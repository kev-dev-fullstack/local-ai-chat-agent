# AI Agent

En liten webbchatt med React/TypeScript i frontend och FastAPI i backend. Backend anropar en OpenAI-kompatibel API, konfigurerad för Ollama som standard.

## Krav

- Python 3.9+
- Node.js 22+
- Ollama med modellen som anges i `OLLAMA_MODEL` (standard: `llama3.1`)

## Kom igång

1. Starta Ollama och hämta modellen:

   ```bash
   ollama pull llama3.1
   ```

2. Skapa lokala miljöfiler från exemplen:

   ```bash
   cp .env.example .env
   cp frontend/.env.example frontend/.env
   ```

3. Installera och starta backend:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r backend/requirements.txt
   uvicorn main:app --app-dir backend --reload
   ```

4. Installera och starta frontend i ett nytt terminalfönster:

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

   Öppna adressen som Vite skriver ut, vanligtvis `http://localhost:5173`.

## Konfiguration

Backend läser `.env` från projektroten:

| Variabel | Standard | Beskrivning |
| --- | --- | --- |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | OpenAI-kompatibel API-basadress |
| `OLLAMA_MODEL` | `llama3.1` | Modellnamn som skickas till API:t |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Tillåtna frontend-origins, separerade med kommatecken |

Frontend läser `VITE_API_BASE_URL` från `frontend/.env`. Lägg aldrig hemligheter i frontendens miljövariabler; `VITE_`-värden bäddas in i klientkoden.

## Kvalitetskontroller

Kör från projektroten:

```bash
cd frontend && npm ci && npm run lint && npm run build
```

Kör backend-tester efter att ha installerat testberoenden:

```bash
python -m pip install -r backend/requirements-dev.txt
python -m pytest backend/tests
```

GitHub Actions kör dessa kontroller vid pull requests och pushar till `main`.

## Projektstruktur

```text
backend/       FastAPI-applikation och backend-tester
frontend/      React-, TypeScript- och Vite-applikation
.env.example  Exempel på lokal backend-konfiguration
```

## Säkerhet och drift

Standardinställningarna är för lokal utveckling. Ange endast betrodda origins i `CORS_ORIGINS` vid driftsättning, och lägg aldrig riktiga nycklar eller `.env`-filer i Git. En publik driftsättning behöver dessutom autentisering, begränsning av anrop och TLS.

## Checklista före publicering

- [ ] Kontrollera att `.env` och andra hemligheter inte ingår i committen.
- [ ] Kör frontendens lint, build och backend-tester lokalt.
- [ ] Välj och lägg till en licens om du vill att andra ska få använda eller distribuera koden.
- [ ] Beskriv projektets syfte, funktioner och begränsningar i GitHub-repositoryts beskrivning.
- [ ] Granska CORS-inställningar och lägg till skydd mot missbruk innan publik driftsättning.
