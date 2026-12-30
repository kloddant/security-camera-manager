const Cameras = () => {
	const [configured, setConfigured] = React.useState([]);
	const [availableLocal, setAvailableLocal] = React.useState([]);
	const [cameraType, setCameraType] = React.useState('');
	const [selectedLocalId, setSelectedLocalId] = React.useState('');
	const [ipUrl, setIpUrl] = React.useState('');
	const [isScanning, setIsScanning] = React.useState(false);
	
	// State for editing resolution
	const [editingId, setEditingId] = React.useState(null);
	const [editWidth, setEditWidth] = React.useState('');
	const [editHeight, setEditHeight] = React.useState('');

	const fetchConfigured = async () => {
		try {
			const res = await fetch('/api/cameras/configured');
			const data = await res.json();
			setConfigured(data);
		} catch (err) {
			console.error("Error loading configured cameras:", err);
		}
	};

	const fetchAvailableLocal = async () => {
		setIsScanning(true);
		try {
			const res = await fetch('/api/cameras/available');
			const data = await res.json();
			setAvailableLocal(data);
		} catch (err) {
			console.error("Error scanning local cameras:", err);
		} finally {
			setIsScanning(false);
		}
	};

	React.useEffect(() => {
		fetchConfigured();
	}, []);

	const handleTypeChange = (e) => {
		const type = e.target.value;
		setCameraType(type);
		setSelectedLocalId('');
		setIpUrl('');
		
		if (type === 'local') {
			fetchAvailableLocal();
		}
	};

	const removeCamera = async (id) => {
		if (!confirm(`Are you sure you want to remove camera ${id}?`)) return;
		try {
			await fetch(`/api/cameras/${id}`, { method: 'DELETE' });
			await fetchConfigured();
		} catch (err) {
			console.error("Error removing camera:", err);
		}
	};

	const startEditing = (cam) => {
		setEditingId(cam.id);
		setEditWidth(cam.width || '');
		setEditHeight(cam.height || '');
	};

	const saveResolution = async (id) => {
		if (editingId === null) return;
		
		try {
			await fetch(`/api/cameras/${id}`, {
				method: 'PUT',
				headers: {'Content-Type': 'application/json'},
				body: JSON.stringify({ width: parseInt(editWidth), height: parseInt(editHeight) })
			});
			setEditingId(null);
			await fetchConfigured();
		} catch (err) {
			console.error("Error updating camera resolution:", err);
			setEditingId(null);
		}
	};

	const addCamera = async () => {
		let cameraData = {};
		if (cameraType === 'local') {
			if (!selectedLocalId) {
				alert("Please select a local camera.");
				return;
			}
			const cam = availableLocal.find(c => c.id === parseInt(selectedLocalId));
			cameraData = { ...cam, type: 'local' };
		} else if (cameraType === 'network') {
			if (!ipUrl) {
				alert("Please enter the camera URL.");
				return;
			}
			cameraData = { id: ipUrl, name: `Network Camera (${ipUrl})`, type: 'network', url: ipUrl };
		}

		try {
			await fetch('/api/cameras', {
				method: 'POST',
				headers: {'Content-Type': 'application/json'},
				body: JSON.stringify(cameraData)
			});
			await fetchConfigured();
			setCameraType('');
			setSelectedLocalId('');
			setIpUrl('');
		} catch (err) {
			console.error("Error adding camera:", err);
		}
	};

	return (
		<div className="settings-section">
			<h3>Configured Cameras</h3>
			<table className="camera-table">
				<thead>
					<tr>
						<th>ID</th>
						<th>Name</th>
						<th>Type</th>
						<th>Resolution</th>
						<th>Action</th>
					</tr>
				</thead>
				<tbody>
					{configured.length === 0 ? (
						<tr><td colSpan="5" style={{textAlign: 'center'}}>No cameras configured.</td></tr>
					) : (
						configured.map(cam => (
							<tr key={cam.id}>
								<td>{cam.id}</td>
								<td>{cam.name}</td>
								<td>{cam.type || 'Unknown'}</td>
								<td>
									{editingId === cam.id ? (
										<div style={{display: 'flex', gap: '5px'}}>
										<input 
											type="number" 
											value={editWidth} 
											onChange={(e) => setEditWidth(e.target.value)} 
											style={{width: '60px', background: '#444', color: 'white', border: '1px solid #666'}}
										/>
										<input 
											type="number" 
											value={editHeight} 
											onChange={(e) => setEditHeight(e.target.value)} 
											style={{width: '60px', background: '#444', color: 'white', border: '1px solid #666'}}
										/>
										<button className="btn-primary" style={{padding: '2px 5px', fontSize: '10px'}} onClick={() => saveResolution(cam.id)}>Save</button>
										</div>
									) : (
										`${cam.width || '?'}x${cam.height || '?'}`
									)}
								</td>
								<td>
									<div style={{display: 'flex', gap: '5px'}}>
										<button className="btn-secondary" onClick={() => startEditing(cam)}>Edit</button>
										<button className="btn-danger" onClick={() => removeCamera(cam.id)}>Remove</button>
									</div>
								</td>
							</tr>
						))
					)}
				</tbody>
			</table>

			<details style={{marginTop: '20px'}}>
				<summary>Add New Camera</summary>
				<div className="add-camera-form">
					<div className="form-group">
						<label>Camera Type:</label>
						<select value={cameraType} onChange={handleTypeChange}>
							<option value="">-- Select Type --</option>
							<option value="local">Local Hardware</option>
							<option value="network">Network Camera</option>
						</select>
					</div>

					{cameraType === 'local' && (
						<div className="form-group">
							<label>Select Camera:</label>
							{isScanning ? (
								<div className="loading-placeholder">Searching for hardware... Please wait.</div>
							) : (
								<select value={selectedLocalId} onChange={(e) => setSelectedLocalId(e.target.value)}>
									<option value="">-- Select Camera --</option>
									{availableLocal
										.filter(cam => !configured.some(conf => conf.id === cam.id))
										.map(cam => (
										<option key={cam.id} value={cam.id}>{cam.name}</option>
									))}
								</select>
							)}
						</div>
					)}

					{cameraType === 'network' && (
						<div className="form-group">
							<label>Camera URL (IP:Port):</label>
							<input 
								type="text" 
								placeholder="e.g. 192.168.1.50:8080" 
								value={ipUrl} 
								onChange={(e) => setIpUrl(e.target.value)} 
							/>
						</div>
					)}

					{cameraType && <button className="btn-primary" onClick={addCamera}>Add Camera</button>}
				</div>
			</details>
		</div>
	);
};
