# Quick Start Guide - 5 Minutes to Running

**Time Required**: 5 minutes  
**Difficulty**: Beginner  
**Platform**: Windows 10/11

---

## Step 1: Extract the Zip (1 minute)

1. Download `middleware-self-healing-v1.1-final.zip`
2. Right-click → **Extract All**
3. Choose folder (e.g., `C:\middleware-platform`)
4. Click **Extract**

---

## Step 2: Install Dependencies (2 minutes)

1. Open **Command Prompt** as Administrator
   - Press `Win + R` → type `cmd` → `Ctrl + Shift + Enter`

2. Go to the folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```

3. Run installation:
   ```batch
   install.bat
   ```

4. Wait for completion (shows "Installation complete!")

---

## Step 3: Start Backend (1 minute)

1. Open **Command Prompt** (regular)
2. Go to the folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```
3. Start backend:
   ```batch
   start_backend.bat
   ```

**Keep this window open!** You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

---

## Step 4: Start Frontend (1 minute)

1. Open a **new Command Prompt** window
2. Go to the folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```
3. Start frontend:
   ```batch
   start_frontend.bat
   ```

Your browser opens automatically at `http://localhost:8501`

---

## You're Done! 🎉

### What You See

The dashboard shows:
- **System Status**: Overall health
- **Instances**: Middleware being monitored
- **Predictions**: Predicted issues
- **Resolved Issues**: Problems fixed

### First Things to Try

1. **Go to Middleware tab** → Click "Add New Middleware Instance"
   - Name: `Apache-Test`
   - Type: `Apache`
   - Host: `192.168.1.100`
   - Port: `80`
   - Click **Add Instance**

2. **Go to Dashboard** → See health metrics

3. **Go to Predictions** → See predicted issues

4. **Go to Remediation** → See scheduled fixes

5. **Go to Agent Logs** → See what agents are doing

---

## Generate Sample Data (Optional)

To see the platform with sample data:

1. Open **Command Prompt**
2. Go to the folder:
   ```batch
   cd C:\middleware-platform\middleware-self-healing
   ```
3. Run:
   ```batch
   python generate_mock_data.py
   ```
4. Refresh your browser (F5)

---

## Stop the Platform

1. **Backend window**: Press `Ctrl + C`
2. **Frontend window**: Press `Ctrl + C`
3. Close both windows

---

## Next Steps

- Read **USER_GUIDE.md** for detailed instructions
- Read **SETUP_GUIDE.md** for configuration options
- Read **ARCHITECTURE.md** for technical details

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Port already in use | Close other applications or restart your computer |
| Python not found | Install Python 3.13 from python.org |
| Module not found | Run `install.bat` again |
| Dashboard won't load | Wait 30 seconds, then refresh (F5) |
| No data showing | Run `python generate_mock_data.py` |

---

**That's it! Your platform is now running.** 🚀

For more information, see the full USER_GUIDE.md
