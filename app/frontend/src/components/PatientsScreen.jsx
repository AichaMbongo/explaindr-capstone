export default function PatientsScreen({
  patients,
  searchQuery,
  onSearch,
  onSelectPatient,
  onViewHistory,
  showRegister,
  onStartRegistration,
  newPatient,
  setNewPatient,
  onRegister,
  onCancelRegistration,
  registrationLoading,
}) {
  return (
    <section className="patients-section"><div className="patients-card">
      <h2 className="section-title">Patients</h2><p className="section-desc">Select a patient to begin screening, or register a new patient.</p>
      <input type="text" className="search-input" placeholder="Search by patient ID or name..." value={searchQuery} onChange={onSearch} />
      {patients.length > 0 && (<div className="patient-list">{patients.map((patient) => (<div key={patient.id} className="patient-row"><div className="patient-info"><span className="patient-id">{patient.patient_id}</span><span className="patient-name">{patient.name}</span><span className="patient-detail">{[patient.age && `${patient.age}y`, patient.sex].filter(Boolean).join(", ")}</span></div><div className="patient-actions"><button className="btn-sm btn-primary-sm" onClick={() => onSelectPatient(patient)}>Screen</button><button className="btn-sm btn-secondary-sm" onClick={() => onViewHistory(patient)}>History</button></div></div>))}</div>)}
      {patients.length === 0 && searchQuery && <p className="no-results">No patients found for "{searchQuery}"</p>}
      <div className="register-section">
        {!showRegister ? <button className="btn-secondary register-toggle" onClick={onStartRegistration}>+ Register New Patient</button> : (
          <div className="register-form"><h3 className="form-title">New Patient</h3><div className="form-grid"><div className="form-field"><label>Patient ID</label><input type="text" value={newPatient.patient_id} readOnly className="input-readonly" /></div><div className="form-field"><label>Full Name *</label><input type="text" disabled={registrationLoading} placeholder="e.g. Jane Wanjiku" value={newPatient.name} onChange={(event) => setNewPatient({ ...newPatient, name: event.target.value })} /></div><div className="form-field"><label>Age</label><input type="number" disabled={registrationLoading} placeholder="e.g. 56" value={newPatient.age} onChange={(event) => setNewPatient({ ...newPatient, age: event.target.value })} /></div><div className="form-field"><label>Sex</label><select disabled={registrationLoading} value={newPatient.sex} onChange={(event) => setNewPatient({ ...newPatient, sex: event.target.value })}><option value="">Select</option><option value="Male">Male</option><option value="Female">Female</option><option value="Other">Other</option></select></div></div><div className="form-actions"><button className="btn-primary" disabled={registrationLoading} onClick={onRegister}>{registrationLoading ? "Registering..." : "Register & Continue"}</button><button className="btn-text" disabled={registrationLoading} onClick={onCancelRegistration}>Cancel</button></div></div>
        )}
      </div>
    </div></section>
  )
}
