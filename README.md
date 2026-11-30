# TinyWorld — ECE 399 starter app

A deliberately small Streamlit project with:
- **Chat** with Maya (mayor), Evan (engineer), or Sofia (doctor).
- A **power shortage** button that activates an emergency scenario.
- A **council meeting** that produces three statements and a final allocation.
- **Objective scoring** of the final allocation against fixed power constraints.
- **CSV logs** recording the prompt version and results.

## Start it locally (Windows PowerShell)

1. Install Python 3.11 or 3.12.
2. Open the extracted folder in VS Code, then open **Terminal → New Terminal**.
3. Create an isolated environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

   If PowerShell prevents activation, you can skip it and run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, then use that same executable to run Streamlit.

4. Start the app:

   ```powershell
   python -m streamlit run app.py
   ```

   Or without activation: `.\.venv\Scripts\python.exe -m streamlit run app.py`.

5. Open the local address shown in the terminal, normally `http://localhost:8501`.
6. Start in **Demo (scripted)** mode. No API key is needed for that mode.

## Enable the real OpenAI API

1. Obtain an API key and ensure your API account has available credits.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
3. Replace `YOUR_KEY_HERE` with your key. **Never commit this file to GitHub.**
4. Switch to **Live API** in the sidebar. The default model is `gpt-5.4-mini` (change it in the sidebar if your API account needs another supported model).

API calls may incur usage charges. ChatGPT subscription and API billing are separate.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository and upload the project files. Make sure `app.py`, `engine.py`, `assets/`, and `requirements.txt` are included.
2. Visit <https://share.streamlit.io> and sign in with GitHub.
3. Select **Create app**, choose your repo/branch, and set the app file to `app.py`.
4. In app settings/secrets, add `OPENAI_API_KEY = "your_key"` if using **Live API**. Do not add this key to GitHub.
5. Deploy. The app gets a shareable `*.streamlit.app` address.

**Caution:** A publicly shared Live API app can spend your API credits if others use it. Keep the app private/restricted where possible, or run it in Demo mode for public demonstrations.

## Test the scoring code

```powershell
python -m unittest discover -s tests -v
```

## Experiment ideas for your professor

Try prompt V1, V2, V3 on the **same** emergency scenario. Repeat each Live API condition several times. The results tab stores CSV logs for the current session only: download them before leaving. Do not report Demo (scripted) scores as AI experiment results.

- **Task success** = allocation satisfies all requirements.
- **Violations** = number of broken rules.
- **Power used** = number of allocated units.
- **API tokens** = total tokens spent per council meeting.

The results are a first prototype, not yet a controlled benchmark. For a stronger final report, add multiple fixed scenarios, repeat trials, compare the same model settings, and keep detailed notes on why you changed each prompt.
