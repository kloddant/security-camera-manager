const Login = ({ onLogin }) => {
	const [username, setUsername] = React.useState('');
	const [password, setPassword] = React.useState('');
	const [totpCode, setTotpCode] = React.useState('');
	const [error, setError] = React.useState('');
	const [showTotp, setShowTotp] = React.useState(false);
	const [isLoading, setIsLoading] = React.useState(false);

	const handleLogin = async (e) => {
		e.preventDefault();
		setError('');
		setIsLoading(true);

		const payload = {
			username: username,
			password: password,
		};

		// If we are in the second stage of auth, include the TOTP code
		if (showTotp) {
			payload.totp_code = totpCode;
		}

		try {
			const res = await fetch('/api/auth/login', {
				method: 'POST',
				headers: { 'Content-Type': 'application/json' },
				body: JSON.stringify(payload),
			});

			if (res.ok) {
				const data = await res.json();
				// Store the JWT in localStorage for persistence across refreshes
				localStorage.setItem('auth_token', data.access_token);
				onLogin();
			} else {
				const errData = await res.json();
				const detail = errData.detail || 'Login failed.';

				// If the server specifically asks for TOTP, reveal the TOTP field
				if (detail === 'Invalid TOTP code.') {
					setShowTotp(true);
					setError('Two-factor authentication is enabled. Please enter your code.');
				} else {
					setError(detail);
				}
			}
		} catch (err) {
			setError('Network error occurred. Please try again.');
		} finally {
			setIsLoading(false);
		}
	};

	return (
		<div className="login-container">
			<div className="login-card">
				<div className="login-header">
					<div className="login-icon">🛡️</div>
					<h2>Secure Login</h2>
					<p>Enter your credentials to access the system</p>
				</div>

				<form onSubmit={handleLogin} className="login-form">
					<div className="form-group">
						<label>Username</label>
						<input 
							type="text" 
							value={username} 
							onChange={(e) => setUsername(e.target.value)} 
							required 
							placeholder="Username"
						/>
					</div>

					<div className="form-group">
						<label>Password</label>
						<input 
							type="password" 
							value={password} 
							onChange={(e) => setPassword(e.target.value)} 
							required 
							placeholder="Password"
						/>
					</div>

					{showTotp && (
						<div className="form-group fade-in">
							<label>TOTP Code</label>
							<input 
								type="text" 
								value={totpCode} 
								onChange={(e) => setTotpCode(e.target.value)} 
								required 
								placeholder="6-digit code"
								maxLength={6}
							/>
						</div>
					)}

					{error && <div className="error-message">{error}</div>}

					<button type="submit" className="login-btn" disabled={isLoading}>
						{isLoading ? 'Authenticating...' : 'Login'}
					</button>
				</form>
			</div>
		</div>
	);
};
