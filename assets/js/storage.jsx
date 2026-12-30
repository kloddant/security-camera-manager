const Storage = () => {
	const [configured, setConfigured] = React.useState([]);
	const [type, setType] = React.useState('');
	const [formData, setFormData] = React.useState({});
	const [isAdding, setIsAdding] = React.useState(false);
	const [editingId, setEditingId] = React.useState(null);

	const fetchConfigured = async () => {
		try {
			const res = await fetch('/api/storage/configured');
			const data = await res.json();
			setConfigured(data);
		} catch (err) {
			console.error("Error loading storage:", err);
		}
	};

	React.useEffect(() => {
		fetchConfigured();
	}, []);

	const handleInputChange = (field, value) => {
		setFormData(prev => ({ ...prev, [field]: value }));
	};

	const saveStorage = async () => {
		const payload = { 
			type, 
			...formData,
			id: editingId || `storage_${Date.now()}`
		};
		
		const method = editingId ? 'PUT' : 'POST';
		const url = editingId ? `/api/storage/${editingId}` : '/api/storage';

		try {
			await fetch(url, {
				method: method,
				headers: {'Content-Type': 'application/json'},
				body: JSON.stringify(payload)
			});
			setIsAdding(false);
			setEditingId(null);
			setType('');
			setFormData({});
			await fetchConfigured();
		} catch (err) {
			console.error("Error saving storage:", err);
		}
	};

	const removeStorage = async (id) => {
		if (!confirm("Remove this storage provider?")) return;
		try {
			await fetch(`/api/storage/${id}`, { method: 'DELETE' });
			await fetchConfigured();
		} catch (err) {
			console.error("Error removing storage:", err);
		}
	};

	const startEdit = (s) => {
		setEditingId(s.id);
		setType(s.type);
		setFormData({ ...s });
		setIsAdding(true);
	};

	return (
		<div className="settings-section">
			<h3>Storage Providers</h3>
			<table className="camera-table">
				<thead>
					<tr>
						<th>Name/ID</th>
						<th>Type</th>
						<th>Retention</th>
						<th>Interval</th>
						<th>Action</th>
					</tr>
				</thead>
				<tbody>
					{configured.length === 0 ? (
						<tr><td colSpan="5" style={{textAlign: 'center'}}>No storage configured.</td></tr>
					) : (
						configured.map(s => (
							<tr key={s.id}>
								<td>{s.name || s.id}</td>
								<td>{s.type}</td>
								<td>{s.retention_days} days</td>
								<td>{s.upload_interval} min</td>
								<td>
									<div style={{display: 'flex', gap: '5px'}}>
										<button onClick={() => startEdit(s)}>Edit</button>
										<button className="btn-danger" onClick={() => removeStorage(s.id)}>Remove</button>
									</div>
								</td>
							</tr>
						))
					)}
				</tbody>
			</table>

			<details style={{marginTop: '20px'}}>
				<summary>{editingId ? 'Edit Storage' : 'Add New Storage'}</summary>
				<div className="add-camera-form">
					<div className="form-group">
						<label>Storage Type:</label>
						<select value={type} onChange={(e) => { setType(e.target.value); setFormData({}); }}>
							<option value="">-- Select Type --</option>
							<option value="filesystem">Local Filesystem</option>
							<option value="ftp">FTP</option>
							<option value="s3">Amazon S3</option>
							<option value="gcp">Google Cloud Storage</option>
						</select>
					</div>

					{type && (
						<div className="form-group">
							<label>Retention (Days):</label>
							<input type="number" value={formData.retention_days || ''} onChange={(e) => handleInputChange('retention_days', e.target.value)} />
							<label>Upload Interval (Minutes):</label>
							<input type="number" value={formData.upload_interval || ''} onChange={(e) => handleInputChange('upload_interval', e.target.value)} />
							
							{type === 'filesystem' && (
								<>
									<label>Root Path:</label>
									<input type="text" value={formData.root_path || ''} onChange={(e) => handleInputChange('root_path', e.target.value)} />
								</>
							)}
							{type === 'ftp' && (
								<>
									<label>Host:</label>
									<input type="text" value={formData.host || ''} onChange={(e) => handleInputChange('host', e.target.value)} />
									<label>User:</label>
									<input type="text" value={formData.user || ''} onChange={(e) => handleInputChange('user', e.target.value)} />
									<label>Password:</label>
									<input type="password" value={formData.password || ''} onChange={(e) => handleInputChange('password', e.target.value)} />
								</>
							)}
							{type === 's3' && (
								<>
									<label>Access Key:</label>
									<input type="text" value={formData.access_key || ''} onChange={(e) => handleInputChange('access_key', e.target.value)} />
									<label>Secret Key:</label>
									<input type="password" value={formData.secret_key || ''} onChange={(e) => handleInputChange('secret_key', e.target.value)} />
									<label>Bucket Name:</label>
									<input type="text" value={formData.bucket || ''} onChange={(e) => handleInputChange('bucket', e.target.value)} />
								</>
							)}
							{type === 'gcp' && (
								<>
									<label>Project ID:</label>
									<input type="text" value={formData.project_id || ''} onChange={(e) => handleInputChange('project_id', e.target.value)} />
									<label>Bucket Name:</label>
									<input type="text" value={formData.bucket || ''} onChange={(e) => handleInputChange('bucket', e.target.value)} />
								</>
							)}
						</div>
					)}
					{type && <button className="btn-primary" onClick={saveStorage}>Save Storage</button>}
				</div>
			</details>
		</div>
	);
};
