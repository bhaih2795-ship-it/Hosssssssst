# PyBotHost Studio (Vercel + 24/7 Python Runner)

## 1. Vercel par Website Host Karein (0 Errors, No 404)
1. Is ZIP file ko extract (unzip) karein.
2. Make sure `index.html` aur `vercel.json` root folder me rahein (kisi sub-folder ke andar nahi).
3. GitHub par ek repo banakar `index.html` aur `vercel.json` upload karein, phir Vercel par **Import Project** karein — website 10 second me live ho jayegi.

## 2. 24/7 Python Bot Execution (Optional Backend)
Agar aap chahte hain ki uploaded `.py` files 24/7 background me run hon:
1. `backend/` folder ko Render, Railway, Koyeb, VPS, ya Termux par upload karein.
2. Run karein:
   ```bash
   pip install -r requirements.txt
   uvicorn server:app --host 0.0.0.0 --port 8000
   ```
3. Apni Vercel website khol kar **24/7 Server Link** tab me server ka URL paste karein.
