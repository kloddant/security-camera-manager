const GeneralSettings = () => {
    const [mode, setMode] = React.useState('continuous');
    const [enabled, setEnabled] = React.useState(true); // New state
    const [isLoading, setIsLoading] = React.useState(false);
    const [message, setMessage] = React.useState('');

    React.useEffect(() => {
        fetchSettings();
    }, []);

    const fetchSettings = async () => {
        try {
            const token = localStorage.getItem('auth_token');
            const headers = { 'Authorization': `Bearer ${token}` };
            
            const modeRes = await fetch('/api/system/recording-mode', { headers });
            const modeData = await modeRes.json();
            setMode(modeData.mode);

            const enabledRes = await fetch('/api/system/recording-enabled', { headers });
            const enabledData = await enabledRes.json();
            setEnabled(enabledData.enabled);
        } catch (err) {
            console.error("Error fetching settings:", err);
        }
    };

    const handleModeChange = async (newMode) => {
        setMode(newMode);
        setIsLoading(true);
        try {
            const token = localStorage.getItem('auth_token');
            await fetch('/api/system/recording-mode', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({ mode: newMode })
            });
            setMessage('Recording mode updated!');
            setTimeout(() => setMessage(''), 3000);
        } catch (err) {
            setMessage('Error updating mode.');
        } finally {
            setIsLoading(false);
        }
    };

    const handleEnabledChange = async (newEnabled) => {
        setEnabled(newEnabled);
        setIsLoading(true);
        try {
            const token = localStorage.getItem('auth_token');
            await fetch('/api/system/recording-enabled', {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
                body: JSON.stringify({ enabled: newEnabled })
            });
            setMessage('Recording status updated!');
            setTimeout(() => setMessage(''), 3000);
        } catch (err) {
            setMessage('Error updating status.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="settings-section">
            <h3>General System Settings</h3>
            
            <div className="form-group">
                <label>Recording Enabled</label>
                <div className="toggle-container">
                    <input 
                        type="checkbox" 
                        checked={enabled} 
                        onChange={(e) => handleEnabledChange(e.target.checked)}
                        disabled={isLoading}
                    />
                    <span>{enabled ? "ON" : "OFF"}</span>
                </div>
                <p className="setting-description">
                    {enabled 
                        ? "System is actively monitoring and recording cameras." 
                        : "All recording processes are stopped."}
                </p>
            </div>

            <div className="form-group">
                <label>Recording Mode</label>
                <select 
                    value={mode} 
                    onChange={(e) => handleModeChange(e.target.value)}
                    disabled={isLoading || !enabled} // Disable mode if recording is off
                >
                    <option value="continuous">Continuous (Save All)</option>
                    <option value="event_based">Event-Based (Save Motion Only)</option>
                </select>
                <p className="setting-description">
                    {mode === 'continuous' 
                        ? "System will save every 60-second chunk to storage." 
                        : "System will only save chunks where motion was detected."}
                </p>
            </div>
            {message && <div className={`status-msg ${message.startsWith('Error') ? 'error' : 'success'}`}>{message}</div>}
        </div>
    );
};
