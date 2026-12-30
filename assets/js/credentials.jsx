const Credentials = () => {
	const [username, setUsername] = React.useState('');
	const [password, setPassword] = React.useState('');
	const [totpSecret, setTotpSecret] = React.useState('');
	const [status, setStatus] = React.useState({ type: '', message: '' });

	const handleSave = async (e) => {
		e.preventDefault();
		setStatus({ type: 'info', message: 'Saving credentials...' });

		const payload = {
			username: username,
			password: password,
			totp_secret: totpSecret,
		};

		// Remove empty fields so we don't overwrite existing config with blanks
		Object.keys(payload).forEach(key => {
			if (payload[key] === '') delete payload[key];
		});

		try {
			const res = await fetch('/api/auth/configure', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(payload),
			});

			if (res.ok) {
				setStatus({ type: 'success', message: 'Credentials updated successfully!' });
				// Clear password field after successful save for security
				setPassword('');
			} else {
				const errData = await res.json();
				setStatus({ type: 'error', message: errData.detail || 'Failed to update credentials.' });
			}
		} catch (err) {
			setStatus({ type: 'error', message: 'Network error occurred while saving.' });
		}
	};

	return (
		<div className="settings-section">
			<h3>User Authentication</h3>
			<p className="settings-description">
				Configure the credentials required for remote access. 
				These settings can only be modified from the local machine.
			</p>

			<form onSubmit={handleSave} className="settings-form">
				<div className="form-group">
					<label>Username</label>
					<input 
						type="text" 
						value={username} 
						onChange={(e) => setUsername(e.target.value)} 
						placeholder="Enter username"
					/>
				</div>

				<div className="form-group">
					<label>Password</label>
					<input 
						type="password" 
						value={password} 
						onChange={(e) => setPassword(e.target.value)} 
						placeholder="Enter new password (leave blank to keep current)"
					/>
				</div>

				<div className="form-group">
					<label>TOTP Secret / Passphrase</label>
					<input 
						type="password" 
						value={totpSecret} 
						onChange={(e) => setTotpSecret(e.target.value)} 
						placeholder="Enter a 16-32 character passphrase for 2FA (leave blank to disable)"
					/>
				</div>

				<button type="submit" className="save-btn">Save Credentials</button>
			</form>

			{status.message && (
				<div className={`status-message ${status.type}`}>
					{status.message}
				</div>
			)}
		</div>
	);
};
