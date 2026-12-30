const Home = () => {
	const [cameras, setCameras] = React.useState([]);

	React.useEffect(() => {
		const loadCameras = async () => {
			try {
				const res = await fetch('/api/cameras/configured');
				const data = await res.json();
				setCameras(data);
			} catch (err) {
				console.error("Error loading cameras:", err);
			}
		};

		loadCameras();
	}, []);

	return (
		<div className="home-container">
			{cameras.length === 0 ? (
				<div className="empty-state">
					<p>No cameras configured. Please go to Settings to add some.</p>
				</div>
			) : (
				<div className="camera-grid">
					{cameras.map(cam => (
						<div key={cam.id} className="camera-box">
							<img src={`/api/video/${cam.id}`} alt={cam.name} />
							<div className="camera-label">{cam.name}</div>
						</div>
					))}
				</div>
			)}
		</div>
	);
};
