# Security Camera Manager 🛡️☁️

**Security Camera Manager** is a local-first video management system (VMS) designed to turn any camera into a security tool. Whether you want to build a comprehensive home security network using IP-based cameras or simply use a computer webcam to protect your room and hardware while you're away, this system provides a professional-grade solution for recording and monitoring. It allows you to record footage locally, view your cameras remotely while you're away, and optionally stream encrypted video chunks to a private AWS S3 bucket for secure, off-site backup.

---

## 👤 End-User Guide

### 🚀 Key Features
- **Local-First Architecture:** 24/7 local recording with selective cloud backup to minimize bandwidth and cost.
- **Smart Recording Modes:** 
    - **Continuous:** Records every single moment to ensure no footage is missed.
    - **Event-Based:** Uses motion detection to only save and upload clips when activity is detected, drastically reducing storage costs.
- **Cloud-Agnostic Redundancy:** Optional streaming of encrypted video directly to your private S3 bucket.
- **Multi-Layer Security:** 
    - **Network Layer:** IP-based access control (Local vs. Remote).
    - **Application Layer:** JWT-based session management.
    - **Strong Auth:** Support for passwords, TOTP (Time-based One-Time Passwords), and FIDO2 hardware security keys.
- **OS-Agnostic:** Runs seamlessly on Windows, macOS, and Linux.
- **Low Overhead:** Optimized stream-copying ensures near-zero CPU impact on the host machine.

### 🛠️ Installation & Setup
1. **Launch:** Run the application executable or start it via Python.
2. **Initial Access:** Open your browser and go to `http://127.0.0.1:8080`.
3. **First-Time Configuration:**
   - Navigate to **Settings** $\rightarrow$ **General**.
   - Set **Recording Enabled** to ON and choose your **Recording Mode** (Continuous or Event-Based).
   - Navigate to **Settings** $\rightarrow$ **Credentials**.
   - Set a **Username** and **Password**.
   - (Optional) Enter a **TOTP Passphrase** (16-32 characters) to enable two-factor authentication.
   - (Optional) Register your **FIDO2 Security Keys**.
4. **Add Cameras:** Go to the **Cameras** tab to scan for local hardware or add IP cameras via RTSP/HTTP URLs.

### ⚙️ Advanced Configuration

#### Running as a Windows Service (NSSM)
To ensure the manager starts automatically on boot and runs in the background, use **NSSM (Non-Sucking Service Manager)**.

1. **Download NSSM:** Get the latest version from [nssm.cc](https://nssm.cc/download).
2. **Install the Service:**
   - Open a Command Prompt as Administrator.
   - Navigate to the NSSM folder and run: `nssm install SecurityCameraManager`
3. **Configure the Service:**
   - **Path:** Select the compiled `.exe` from the `dist` folder.
   - **Startup directory:** Select the folder containing the `.exe`.
4. **Set the User Account (Critical):**
   - Go to the **Log on** tab in the NSSM window.
   - Select **This account** and enter your Windows username and password.
   - *Note: If you leave this as "Local System account", the app will look for the configuration in the System32 profile instead of your user home directory.*
5. **Start the Service:** Click **Install service**, then start it via the Windows Services manager (`services.msc`) or by running `nssm start SecurityCameraManager`.

#### AWS S3 Setup (Optional)
If you wish to use cloud redundancy, configure your S3 bucket details in the **Storage** tab. 

**⚠️ Important: IAM Permissions**
It is the user's responsibility to configure the AWS IAM user associated with the provided Access Key. To function correctly, the IAM user must be granted the following permissions for the target bucket:
- `s3:PutObject` (To upload video clips)
- `s3:DeleteObject` (To remove expired clips based on retention settings)
- `s3:ListBucket` (To identify files for cleanup)

**⚠️ Important: Lifecycle Policy**
To prevent unexpected AWS costs, you **must** configure a Lifecycle Policy on your S3 bucket to automatically purge old data:
1. Log into the **AWS S3 Console** $\rightarrow$ **Management** tab $\rightarrow$ **Create lifecycle rule**.
2. **Rule Name:** `ExpireOldVideo` | **Scope:** All objects.
3. **Action:** Check "Expire current versions of objects" $\rightarrow$ **Days after creation:** `1` (or your preferred retention).

#### Remote Access
By default, the server binds to `127.0.0.1` for security. To access the dashboard from other devices on your network:
1. Open `~/.security_camera_manager/config.json`.
2. Change `"host": "127.0.0.1"` to `"host": "0.0.0.0"`.
3. Restart the application.
4. Access the GUI via `http://<your-computer-ip>:8080`.

---

## 🛠️ Developer Guide

### 📋 Prerequisites
- **Python 3.10+**
- **Dependencies:** Install via `pip install -r requirements.txt`.

### 🏗️ Project Structure
- `main.py`: Application entry point and orchestrator.
- `server.py`: FastAPI backend and REST API.
- `auth.py`: Security logic (JWT, TOTP, FIDO2).
- `recorder.py`: FFmpeg piping, motion detection, and in-memory buffer management.
- `storage.py`: Abstracted storage providers (S3, Local, FTP).
- `camera.py`: Hardware abstraction for local and network cameras.
- `assets/`: Frontend React components and static files.

### 🎥 FFmpeg Binary Setup
The application requires FFmpeg binaries to handle video recording. To keep the repository lightweight, these binaries are not included in the Git repo. You must provide them manually before running the app or building the executable.
1. Create a `bin/` folder in the project root.
2. Download the FFmpeg executable for your target operating system (e.g., from [ffmpeg.org](https://ffmpeg.org/download.html)).
3. Rename the downloaded binary to the following exact name based on the OS:
   - **Windows:** `ffmpeg_win.exe`
   - **macOS:** `ffmpeg_mac`
   - **Linux:** `ffmpeg_linux`
4. Place the renamed binary into the `bin/` folder.
*Note: If you are building a cross-platform executable, include all three binaries in the `bin/` folder.*

### 📦 Building the Executable

To package the application into a standalone executable, use **PyInstaller**. The project uses a `.spec` file to ensure that complex dependencies (like OpenCV and FIDO2) and the bundled FFmpeg binaries are correctly included.

**⚠️ Important:** You must run these commands from within your activated virtual environment (`venv`) to ensure all dependencies are correctly bundled.

#### 1. Install Build Dependencies
Ensure you have the required libraries installed:
```bash
pip install -r requirements.txt
```

#### 2. Run the Build
Use the provided `main.spec` file to compile the application. This ensures all data files in `assets/` and the FFmpeg binaries in `bin/` are packaged correctly.

**Build Command:**
```bash
python -m PyInstaller --clean main.spec
```

#### 3. Execution & Management
- **Location:** The final executable will be located in the `dist/` folder as `main.exe`.
- **Behavior:** The application is configured to run without a console window (`--noconsole`). 
- **System Tray:** Once started, the program runs as a background process. You can manage it via the **System Tray Icon** (bottom right of the taskbar), which provides a **Quit** option to shut down the server and all recording processes.
- **Verification:** If the application does not appear to start, check the **Task Manager** to confirm `main.exe` is running in the background.
