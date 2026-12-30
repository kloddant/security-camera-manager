const Settings = () => {
	const [tab, setTab] = React.useState('general'); // Changed default to 'general'

	return (
		<div className="settings-container">
			<h2>Settings</h2>
			<div className="tab-bar">
				<button className={tab === 'general' ? 'active' : ''} onClick={() => setTab('general')}>General</button>
				<button className={tab === 'credentials' ? 'active' : ''} onClick={() => setTab('credentials')}>Credentials</button>
				<button className={tab === 'cameras' ? 'active' : ''} onClick={() => setTab('cameras')}>Cameras</button>
				<button className={tab === 'storage' ? 'active' : ''} onClick={() => setTab('storage')}>Storage</button>
			</div>
			<div className="tab-content">
				{tab === 'general' && <GeneralSettings />}
				{tab === 'credentials' && <Credentials />}
				{tab === 'cameras' && <Cameras />}
				{tab === 'storage' && <Storage />}
			</div>
		</div>
	);
};
