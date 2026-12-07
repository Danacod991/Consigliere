# Consigliere: Render setup

This separate app is inspired by Consigliere, not a connection to the original agent. It does not have its memory, skills, files, browsing, or integrations. Conversation history is stored in your browser on each device and sent to OpenAI when you ask for a response. Clearing site data deletes it.

## Deploy

1. Create a private GitHub repository and upload the files in this folder. Do not upload your API key or passwords.
2. On Render, create a Web Service and connect the repository. Choose Python as the runtime, use `python -m compileall .` as the build command, and `python server.py` as the start command.
3. Add these environment variables in Render, without quotation marks:
   - `OPENAI_API_KEY`: your OpenAI API key.
   - `APP_USERNAME`: a username of your choice, without a colon.
   - `APP_PASSWORD`: a long, unique, randomly generated password.
   - `HOST`: `0.0.0.0`.
   - Optional `OPENAI_MODEL`: a model available to your API account. Defaults to `gpt-6.2-astra`.
4. Deploy. Open your `https://...onrender.com` address and enter the app username and password when prompted. Use HTTPS only; never enter the password over plain HTTP.
5. On Android Chrome, open the HTTPS address, then select the three-dot menu and Install app or Add to Home screen.

Render and OpenAI may charge separately. Configure OpenAI project usage limits and monitor both accounts. The app limits requests to 30 per hour per server process, but this resets on restart and is not a hard spending cap. The app uses a single shared browser login, with no account recovery or multi-user isolation. Basic authentication is not a substitute for a complete production security system. Keep passwords strong and do not share them. The server is a simple personal-use starter, not a hardened production service.

## Run locally

Requires Python 3.9+. Set `OPENAI_API_KEY`, `APP_USERNAME`, and `APP_PASSWORD` as environment variables, then run `python3 server.py` and open `http://127.0.0.1:8000` on the same computer. Do not use plain HTTP across a network.
