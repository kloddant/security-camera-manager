const App = () => {
	const [page, setPage] = React.useState('home');
	const [isLoggedIn, setIsLoggedIn] = React.useState(false);
	const [isLocal, setIsLocal] = React.useState(false);
	const [credentialsConfigured, setCredentialsConfigured] = React.useState(false);

	React.useEffect(() => {
		const initializeApp = async () => {
			try {
				// Check local status
				const localRes = await fetch('/api/system/local');
				const localData = await localRes.json();
				setIsLocal(localData.is_local);

				// Check if credentials are configured
				const authRes = await fetch('/api/auth/status');
				const authData = await authRes.json();
				setCredentialsConfigured(authData.configured);
			} catch (err) {
				console.error("Error initializing app:", err);
			}
		};

		initializeApp();
	}, []);

	const navigate = (p) => {
		if (p === 'settings' && !isLocal) {
			alert("Settings are only accessible from the local machine (127.0.0.1).");
			return;
		}
		setPage(p);
	};

	return (
		<div className="app-container">
			<nav className="top-nav">
				<div className="nav-links">
					<button onClick={() => navigate('home')}>Home</button>
					<button onClick={() => navigate('settings')}>Settings</button>
					{credentialsConfigured && (
						<>
							{isLoggedIn ? (
								<button onClick={() => { setIsLoggedIn(false); navigate('home'); }}>Logout</button>
							) : (
								<button onClick={() => navigate('login')}>Login</button>
							)}
						</>
					)}
				</div>
			</nav>
			<div className="page-content">
				{page === 'home' && <Home />}
				{page === 'login' && <Login onLogin={() => { setIsLoggedIn(true); navigate('home'); }} />}
				{page === 'settings' && <Settings />}
			</div>
		</div>
	);
};

ReactDOM.render(<App />, document.querySelector('main'));
