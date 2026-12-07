
import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';

import {
  submitComplaint,
  fetchComplaints,
  fetchCurrentUser,
  getToken,
  login,
  registerResident,
  logout,
  updateComplaintStatus as apiUpdateComplaintStatus,
} from './api';

import './style.css';
import { ComplaintIntelligence, CivicRiskRadar } from './OfficerIntelligence';
import {usePriorityWorkspace, PriorityControls, SavedPriorityBadge, OfficerPhoto} from './OfficerWorkspace';

const CATEGORIES = [
  { label: 'Blocked Drain', value: 'blocked_drain' },
  { label: 'Flooding', value: 'flooding' },
  { label: 'Pothole', value: 'pothole' },
  { label: 'Illegal Dumping', value: 'illegal_dumping' },
  { label: 'Broken Streetlight', value: 'streetlight_out' },
  { label: 'Bad Odour', value: 'bad_odour' },
];

const STATUSES = [
  { label: 'Submitted', value: 'submitted' },
  { label: 'Under Review', value: 'under_review' },
  { label: 'In Progress', value: 'in_progress' },
  { label: 'Resolved', value: 'resolved' },
  { label: 'Rejected', value: 'rejected' },
];

function formatCategory(category) {
  const found = CATEGORIES.find((item) => item.value === category);
  return found ? found.label : 'Uncategorised';
}

function formatStatus(status) {
  const found = STATUSES.find((item) => item.value === status);
  return found ? found.label : 'Unknown';
}

function formatDate(dateValue) {
  if (!dateValue) return 'Not available';

  const date = new Date(dateValue);

  return Number.isNaN(date.getTime())
    ? 'Not available'
    : date.toLocaleString();
}

function formatRegion(region) {
  if (!region) return 'Not assigned';

  const value = region.toLowerCase();

  if (value === 'island') return 'Penang Island';
  if (value === 'mainland') return 'Penang Mainland';

  return region;
}

function App() {
  // AUTHENTICATION
  const [user, setUser] = useState(null);
  const [authMode, setAuthMode] = useState('login');
  const [authForm, setAuthForm] = useState({
    full_name: '',
    email: '',
    password: '',
  });
  const [authLoading, setAuthLoading] = useState(false);
  const [checkingSession, setCheckingSession] = useState(true);

  // APPLICATION DATA
  const [records, setRecords] = useState([]);
  const [message, setMessage] = useState('');

  // COMPLAINT FORM
  const [photo, setPhoto] = useState(null);
  const [photoPreview, setPhotoPreview] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: '',
    category: '',
    description: '',
  });

  // OFFICER DASHBOARD
  const [isLoadingRecords, setIsLoadingRecords] = useState(false);
  const [statusSelections, setStatusSelections] = useState({});
  const [updatingIds, setUpdatingIds] = useState([]);

  // OFFICER FILTERS
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [regionFilter, setRegionFilter] = useState('all');

  // RESTORE EXISTING SESSION
  useEffect(() => {
    async function restoreSession() {
      if (!getToken()) {
        setCheckingSession(false);
        return;
      }

      try {
        const currentUser = await fetchCurrentUser();
        setUser(currentUser);

        const data = await fetchComplaints();
        const complaintRecords = Array.isArray(data) ? data : [];

        setRecords(complaintRecords);

        const selections = {};
        complaintRecords.forEach((record) => {
          selections[record.complaint_id] = record.status;
        });

        setStatusSelections(selections);
      } catch (error) {
        console.error('Session restoration failed:', error);
        logout();
        setUser(null);
      } finally {
        setCheckingSession(false);
      }
    }

    restoreSession();
  }, []);

  // IMAGE PREVIEW
  useEffect(() => {
    if (!photo) {
      setPhotoPreview('');
      return;
    }

    const previewUrl = URL.createObjectURL(photo);
    setPhotoPreview(previewUrl);

    return () => URL.revokeObjectURL(previewUrl);
  }, [photo]);

  // AUTHENTICATION FORM
  function updateAuthForm(event) {
    const { name, value } = event.target;

    setAuthForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  async function handleAuthSubmit(event) {
    event.preventDefault();
    setMessage('');

    try {
      setAuthLoading(true);

      let result;

      if (authMode === 'register') {
        result = await registerResident(
          authForm.full_name,
          authForm.email,
          authForm.password
        );
      } else {
        result = await login(
          authForm.email,
          authForm.password
        );
      }

      setUser(result.user);

      setAuthForm({
        full_name: '',
        email: '',
        password: '',
      });

      setMessage(`Welcome, ${result.user.full_name}!`);

      await loadComplaints();
    } catch (error) {
      console.error('Authentication error:', error);
      setMessage(error.message || 'Authentication failed.');
    } finally {
      setAuthLoading(false);
    }
  }

  function switchAuthMode(mode) {
    setAuthMode(mode);
    setMessage('');

    setAuthForm({
      full_name: '',
      email: '',
      password: '',
    });
  }

  // LOGOUT
  function handleLogout() {
    logout();

    setUser(null);
    setRecords([]);
    setPhoto(null);

    setSearchTerm('');
    setStatusFilter('all');
    setRegionFilter('all');

    setForm({
      title: '',
      category: '',
      description: '',
    });

    setMessage('You have been logged out.');
  }

  // LOAD COMPLAINT RECORDS
  async function loadComplaints() {
    try {
      setIsLoadingRecords(true);

      const data = await fetchComplaints();
      const complaintRecords = Array.isArray(data) ? data : [];

      setRecords(complaintRecords);

      const selections = {};

      complaintRecords.forEach((record) => {
        selections[record.complaint_id] = record.status;
      });

      setStatusSelections(selections);

      return complaintRecords;
    } catch (error) {
      console.error('Loading complaints error:', error);
      setMessage(error.message || 'Unable to load complaints.');
      throw error;
    } finally {
      setIsLoadingRecords(false);
    }
  }

  // COMPLAINT FORM
  function updateForm(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function handlePhotoChange(event) {
    const selectedFile = event.target.files?.[0];

    if (!selectedFile) return;

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp',
    ];

    if (!allowedTypes.includes(selectedFile.type)) {
      setMessage('Please upload a JPG, PNG or WEBP image.');
      event.target.value = '';
      return;
    }

    if (selectedFile.size > 5 * 1024 * 1024) {
      setMessage('Image size must not exceed 5 MB.');
      event.target.value = '';
      return;
    }

    setPhoto(selectedFile);
    setMessage('');
  }

  // SUBMIT COMPLAINT
  async function handleSubmit(event) {
    event.preventDefault();

    if (
      !form.title.trim() ||
      !form.category ||
      !form.description.trim()
    ) {
      setMessage('Please complete all required fields.');
      return;
    }

    if (!photo) {
      setMessage('Please upload a photograph of the problem.');
      return;
    }

    try {
      setIsSubmitting(true);
      setMessage('Submitting your complaint...');

      const formData = new FormData();

      formData.append('title', form.title.trim());
      formData.append('description', form.description.trim());
      formData.append('category', form.category);
      formData.append('image', photo);

      const result = await submitComplaint(formData);

      setMessage(
        `Complaint submitted successfully! Reference: ${result.complaint.complaint_id}`
      );

      setForm({
        title: '',
        category: '',
        description: '',
      });

      setPhoto(null);

      const photoInput = document.getElementById('photo');
      if (photoInput) photoInput.value = '';

      await loadComplaints();
    } catch (error) {
      console.error('Complaint submission error:', error);
      setMessage(error.message || 'Unable to submit your complaint.');
    } finally {
      setIsSubmitting(false);
    }
  }

  // OFFICER STATUS MANAGEMENT
  function handleStatusSelection(complaintId, newStatus) {
    setStatusSelections((previous) => ({
      ...previous,
      [complaintId]: newStatus,
    }));
  }

  async function updateComplaintStatus(complaintId) {
    const selectedStatus = statusSelections[complaintId];

    const currentRecord = records.find(
      (record) => record.complaint_id === complaintId
    );

    if (!currentRecord || !selectedStatus) {
      setMessage('Complaint record or selected status not found.');
      return;
    }

    if (currentRecord.status === selectedStatus) {
      setMessage('This complaint already has the selected status.');
      return;
    }

    try {
      setUpdatingIds((previous) => [...previous, complaintId]);
      setMessage('Updating complaint status...');

      const result = await apiUpdateComplaintStatus(
        complaintId,
        selectedStatus
      );

      const updatedComplaint = result.complaint;

      setRecords((previous) =>
        previous.map((record) =>
          record.complaint_id === complaintId
            ? updatedComplaint
            : record
        )
      );

      setStatusSelections((previous) => ({
        ...previous,
        [complaintId]: updatedComplaint.status,
      }));

      setMessage(
        `Complaint status successfully changed to ${formatStatus(updatedComplaint.status)}.`
      );
    } catch (error) {
      console.error('Status update error:', error);
      setMessage(error.message || 'Unable to update complaint status.');
    } finally {
      setUpdatingIds((previous) =>
        previous.filter((id) => id !== complaintId)
      );
    }
  }

  const priorityWorkspace = usePriorityWorkspace(user, records);

  // FILTER COMPLAINT RECORDS
  const filteredRecords = priorityWorkspace.order(records.filter((record) => {
    const search = searchTerm.trim().toLowerCase();

    const searchableValues = [
      record.title,
      record.description,
      record.address,
      record.complaint_id,
    ];

    const matchesSearch =
      !search ||
      searchableValues.some((value) =>
        String(value || '').toLowerCase().includes(search)
      );

    const matchesStatus =
      statusFilter === 'all' ||
      record.status === statusFilter;

    const normalizedRegion = String(record.region || '').toLowerCase();

    const matchesRegion =
      regionFilter === 'all' ||
      normalizedRegion === regionFilter;

    return matchesSearch && matchesStatus && matchesRegion;
  }));

  function resetFilters() {
    setSearchTerm('');
    setStatusFilter('all');
    setRegionFilter('all');
  }

  const isOfficer = user?.role === 'officer';

  // LOADING SCREEN
  if (checkingSession) {
    return (
      <main className="app-container">
        <div className="content-card">
          <h2>Loading CivicPulse AI...</h2>
          <p>Checking your account session.</p>
        </div>
      </main>
    );
  }

  // LOGIN / REGISTRATION SCREEN
  if (!user) {
    return (
      <main className="app-container">
        <header className="app-header">
          <div className="brand">
            <div className="brand-icon">CP</div>
            <div>
              <h1>CivicPulse AI</h1>
              <p>Smarter communities. Better cities.</p>
            </div>
          </div>

          <span className="prototype-label">
            PENANG PROTOTYPE
          </span>
        </header>

        <section
          className="content-card"
          style={{
            maxWidth: '480px',
            margin: '45px auto',
          }}
        >
          <div className="section-heading">
            <span className="eyebrow">
              {authMode === 'login'
                ? 'WELCOME BACK'
                : 'JOIN YOUR COMMUNITY'}
            </span>

            <h2>
              {authMode === 'login'
                ? 'Sign in to CivicPulse'
                : 'Create a Resident Account'}
            </h2>

            <p>
              {authMode === 'login'
                ? 'Access your CivicPulse account to report and manage community complaints.'
                : 'Register as a Penang resident to report and track community problems.'}
            </p>
          </div>

          <div className="portal-navigation">
            <button
              type="button"
              className={
                authMode === 'login'
                  ? 'nav-button active'
                  : 'nav-button'
              }
              onClick={() => switchAuthMode('login')}
            >
              Login
            </button>

            <button
              type="button"
              className={
                authMode === 'register'
                  ? 'nav-button active'
                  : 'nav-button'
              }
              onClick={() => switchAuthMode('register')}
            >
              Resident Registration
            </button>
          </div>

          <form
            className="complaint-form"
            onSubmit={handleAuthSubmit}
          >
            {authMode === 'register' && (
              <div className="form-group">
                <label htmlFor="auth-full-name">Full Name</label>

                <input
                  id="auth-full-name"
                  name="full_name"
                  type="text"
                  placeholder="Enter your full name"
                  value={authForm.full_name}
                  onChange={updateAuthForm}
                  minLength={2}
                  maxLength={150}
                  required
                />
              </div>
            )}

            <div className="form-group">
              <label htmlFor="auth-email">Email Address</label>

              <input
                id="auth-email"
                name="email"
                type="email"
                placeholder="Enter your email"
                value={authForm.email}
                onChange={updateAuthForm}
                maxLength={255}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="auth-password">Password</label>

              <input
                id="auth-password"
                name="password"
                type="password"
                placeholder="Enter your password"
                value={authForm.password}
                onChange={updateAuthForm}
                minLength={authMode === 'register' ? 12 : 1}
                maxLength={128}
                required
              />

              {authMode === 'register' && (
                <small>
                  Password must contain at least 12 characters.
                </small>
              )}
            </div>

            <button
              type="submit"
              className="submit-button"
              disabled={authLoading}
            >
              {authLoading
                ? 'Please wait...'
                : authMode === 'login'
                  ? 'Sign In'
                  : 'Create Resident Account'}
            </button>
          </form>

          <p
            style={{
              marginTop: '20px',
              fontSize: '13px',
              color: '#64748b',
              textAlign: 'center',
            }}
          >
            Officers must use their administrator-created accounts.
            Public officer registration is not available.
          </p>
        </section>

        {message && (
          <div
            className="feedback-message"
            role="status"
            aria-live="polite"
          >
            {message}
          </div>
        )}

        <footer className="app-footer">
          <p>
            CivicPulse AI | CAT304 Group Project | Penang, Malaysia
          </p>
        </footer>
      </main>
    );
  }

  // AUTHENTICATED APPLICATION
  return (
    <main className="app-container">
      {/* HEADER */}
      <header className="app-header">
        <div className="brand">
          <div className="brand-icon">CP</div>

          <div>
            <h1>CivicPulse AI</h1>
            <p>Smarter communities. Better cities.</p>
          </div>
        </div>

        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            flexWrap: 'wrap',
          }}
        >
          <span className="prototype-label">
            PENANG PROTOTYPE
          </span>

          <button
            type="button"
            className="nav-button"
            onClick={handleLogout}
          >
            Logout
          </button>
        </div>
      </header>

      {/* ACCOUNT INFORMATION */}
      <div
        className="content-card"
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexWrap: 'wrap',
          gap: '12px',
          marginBottom: '22px',
        }}
      >
        <div>
          <strong>Welcome, {user.full_name}</strong>
          <p style={{ margin: '5px 0 0', color: '#64748b' }}>
            {user.email}
          </p>
        </div>

        <span className="prototype-label">
          {isOfficer ? 'OFFICER ACCOUNT' : 'RESIDENT ACCOUNT'}
        </span>
      </div>

      {/* RESIDENT PORTAL */}
      {!isOfficer ? (
        <section className="content-card">
          <div className="section-heading">
            <span className="eyebrow">COMMUNITY REPORTING</span>

            <h2>Report a Community Problem</h2>

            <p>
              Help improve your neighbourhood by reporting an issue.
              Your complaints are linked to your resident account.
            </p>
          </div>

          <form
            className="complaint-form"
            onSubmit={handleSubmit}
          >
            <div className="form-group">
              <label htmlFor="title">Complaint Title *</label>

              <input
                id="title"
                name="title"
                type="text"
                placeholder="Example: Blocked drain near my house"
                value={form.title}
                onChange={updateForm}
                maxLength={120}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="category">Problem Category *</label>

              <select
                id="category"
                name="category"
                value={form.category}
                onChange={updateForm}
                required
              >
                <option value="">Select a problem category</option>

                {CATEGORIES.map((category) => (
                  <option
                    key={category.value}
                    value={category.value}
                  >
                    {category.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label htmlFor="description">
                Problem Description *
              </label>

              <textarea
                id="description"
                name="description"
                placeholder="Describe the problem, its location, and how it affects the community..."
                rows={5}
                value={form.description}
                onChange={updateForm}
                maxLength={1000}
                required
              />

              <small>
                {form.description.length}/1000 characters
              </small>
            </div>

            <div className="form-group">
              <label htmlFor="photo">Upload a Photograph *</label>

              <div className="upload-area">
                <input
                  id="photo"
                  type="file"
                  accept=".jpg,.jpeg,.png,.webp"
                  onChange={handlePhotoChange}
                />

                <p>
                  Choose a photograph showing the reported problem.
                </p>

                <small>
                  JPG, PNG or WEBP. Maximum size: 5 MB.
                </small>
              </div>

              {photoPreview && (
                <div className="image-preview">
                  <img
                    src={photoPreview}
                    alt="Selected complaint"
                  />

                  <div className="image-details">
                    <strong>{photo.name}</strong>

                    <span>
                      {(photo.size / (1024 * 1024)).toFixed(2)} MB
                    </span>

                    <button
                      type="button"
                      className="remove-photo"
                      onClick={() => {
                        setPhoto(null);

                        const input = document.getElementById('photo');
                        if (input) input.value = '';
                      }}
                    >
                      Remove photograph
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div className="form-group">
              <label>Problem Location *</label>

              <div className="location-placeholder">
                <div className="location-symbol">⌖</div>

                <div>
                  <strong>Choose your problem location</strong>

                  <p>
                    Interactive map, address search and current-location
                    selection will be integrated with the location module.
                  </p>
                </div>

                <span className="coming-soon">Coming next</span>
              </div>

              <small>
                The system will identify the appropriate council
                (MBPP or MBSP) from the selected location.
              </small>
            </div>

            <button
              type="submit"
              className="submit-button"
              disabled={isSubmitting}
            >
              {isSubmitting
                ? 'Submitting Complaint...'
                : 'Submit Complaint Report'}
            </button>
          </form>

          {/* RESIDENT COMPLAINT HISTORY */}
          <h3 className="records-heading">
            My Complaint History ({records.length})
          </h3>

          {records.length > 0 ? (
            <div className="records-list">
              {records.map((record) => (
                <article
                  className="record-card"
                  key={record.complaint_id}
                >
                  <strong>{record.title}</strong>

                  <p>
                    <strong>Category:</strong>{' '}
                    {formatCategory(record.category)}
                  </p>

                  <p>{record.description}</p>

                  <p>
                    <strong>Status:</strong>{' '}
                    {formatStatus(record.status)}
                  </p>

                  <small>
                    Submitted: {formatDate(record.created_at)}
                  </small>

                  <p style={{ overflowWrap: 'anywhere' }}>
                    <strong>Reference:</strong>{' '}
                    {record.complaint_id}
                  </p>
                </article>
              ))}
            </div>
          ) : (
            <p className="empty-state">
              You have not submitted any complaints yet.
            </p>
          )}

          <button
            type="button"
            className="nav-button"
            onClick={loadComplaints}
            disabled={isLoadingRecords}
          >
            {isLoadingRecords ? 'Refreshing...' : 'Refresh My Complaints'}
          </button>
        </section>
      ) : (
        /* OFFICER DASHBOARD */
        <section className="content-card">
          <div className="section-heading">
            <span className="eyebrow">ADMINISTRATION</span>

            <h2>Officer Dashboard</h2>

            <p>
              Monitor community complaints and manage their
              progress through the complaint management system.
            </p>
          </div>

          {/* DASHBOARD SUMMARY */}
          <div className="dashboard-filters">
            <div className="filter-placeholder">
              <strong>Total Complaints</strong>
              <p>{records.length} records</p>
            </div>

            <div className="filter-placeholder">
              <strong>Submitted</strong>
              <p>
                {records.filter(
                  (record) => record.status === 'submitted'
                ).length} complaints
              </p>
            </div>

            <div className="filter-placeholder">
              <strong>Under Review</strong>
              <p>
                {records.filter(
                  (record) => record.status === 'under_review'
                ).length} complaints
              </p>
            </div>

            <div className="filter-placeholder">
              <strong>In Progress</strong>
              <p>
                {records.filter(
                  (record) => record.status === 'in_progress'
                ).length} complaints
              </p>
            </div>

            <div className="filter-placeholder">
              <strong>Resolved</strong>
              <p>
                {records.filter(
                  (record) => record.status === 'resolved'
                ).length} complaints
              </p>
            </div>
          </div>

          {/* REFRESH RECORDS */}
          <button
            type="button"
            className="submit-button"
            onClick={loadComplaints}
            disabled={isLoadingRecords}
          >
            {isLoadingRecords
              ? 'Loading Records...'
              : 'Refresh Complaint Records'}
          </button>

          {/* CIVICPULSE RISK RADAR */}
          <CivicRiskRadar key={JSON.stringify(records.map(r => [r.complaint_id, r.updated_at, r.latitude, r.longitude, r.region]))} />

          <PriorityControls workspace={priorityWorkspace} records={records}/><br/>
          {/* FILTER PANEL */}
          <div
            style={{
              marginTop: '28px',
              padding: '20px',
              background: '#f8fafc',
              border: '1px solid #e2e8f0',
              borderRadius: '12px',
            }}
          >
            <div style={{ marginBottom: '16px' }}>
              <h3 style={{ margin: '0 0 5px' }}>
                Search and Filter Complaints
              </h3>

              <p style={{ margin: 0, color: '#64748b', fontSize: '13px' }}>
                Find complaints using keywords, status or region.
              </p>
            </div>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))',
                gap: '14px',
              }}
            >
              <div className="form-group" style={{ margin: 0 }}>
                <label htmlFor="complaint-search">
                  Search Complaints
                </label>

                <input
                  id="complaint-search"
                  type="search"
                  placeholder="Title, description or ID..."
                  value={searchTerm}
                  onChange={(event) => setSearchTerm(event.target.value)}
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                  }}
                />
              </div>

              <div className="form-group" style={{ margin: 0 }}>
                <label htmlFor="status-filter">
                  Filter by Status
                </label>

                <select
                  id="status-filter"
                  value={statusFilter}
                  onChange={(event) => setStatusFilter(event.target.value)}
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                  }}
                >
                  <option value="all">All Statuses</option>

                  {STATUSES.map((status) => (
                    <option
                      key={status.value}
                      value={status.value}
                    >
                      {status.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group" style={{ margin: 0 }}>
                <label htmlFor="region-filter">
                  Filter by Region
                </label>

                <select
                  id="region-filter"
                  value={regionFilter}
                  onChange={(event) => setRegionFilter(event.target.value)}
                  style={{
                    width: '100%',
                    boxSizing: 'border-box',
                  }}
                >
                  <option value="all">All Regions</option>
                  <option value="island">Penang Island</option>
                  <option value="mainland">Penang Mainland</option>
                </select>
              </div>
            </div>

            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: '12px',
                marginTop: '16px',
              }}
            >
              <p style={{ margin: 0, color: '#475569', fontSize: '14px' }}>
                Showing <strong>{filteredRecords.length}</strong> of{' '}
                <strong>{records.length}</strong> complaints
              </p>

              <button
                type="button"
                className="nav-button"
                onClick={resetFilters}
                style={{ width: 'auto' }}
              >
                Reset Filters
              </button>
            </div>
          </div>

          {/* COMPLAINT RECORDS */}
          <h3 className="records-heading">
            Complaint Records ({filteredRecords.length})
          </h3>

          {filteredRecords.length > 0 ? (
            <div className="records-list">
              {filteredRecords.map((record) => {
                const selectedStatus =
                  statusSelections[record.complaint_id] ??
                  record.status;

                const isUpdating =
                  updatingIds.includes(record.complaint_id);

                return (
                  <article
                    className="record-card"
                    key={record.complaint_id}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        flexWrap: 'wrap',
                        gap: '10px',
                      }}
                    >
                      <strong>
                        {record.title || 'Untitled Complaint'}
                      </strong>

                      <span
                        className={`status-label status-${record.status}`}
                      >
                        {formatStatus(record.status)}
                      </span>
                    </div>

                    <p>
                      <strong>Category:</strong>{' '}
                      {formatCategory(record.category)}
                    </p>

                    <p>
                      {record.description || 'No description available.'}
                    </p>

                    <div
                      style={{
                        marginTop: '12px',
                        fontSize: '13px',
                        color: '#64748b',
                        overflowWrap: 'anywhere',
                      }}
                    >
                      <p>
                        <strong>Reference ID:</strong>{' '}
                        {record.complaint_id}
                      </p>

                      <p>
                        <strong>Location:</strong>{' '}
                        {record.address || 'Not provided'}
                      </p>

                      <p>
                        <strong>Region:</strong>{' '}
                        {formatRegion(record.region)}
                      </p>

                      <p>
                        <strong>Council:</strong>{' '}
                        {record.council || 'Not assigned'}
                      </p>

                      <p>
                        <strong>Submitted:</strong>{' '}
                        {formatDate(record.created_at)}
                      </p>

                      <p>
                        <strong>Last Updated:</strong>{' '}
                        {formatDate(record.updated_at)}
                      </p>

                      {record.resolved_at && (
                        <p>
                          <strong>Resolved At:</strong>{' '}
                          {formatDate(record.resolved_at)}
                        </p>
                      )}
                    </div>

                    <SavedPriorityBadge saved={priorityWorkspace.saved(record)}/>
                    <OfficerPhoto key={`${record.complaint_id}:${record.image_path}`} record={record}/>
                    <ComplaintIntelligence
                      key={`${record.complaint_id}:${record.updated_at || record.status}:${records.length}`}
                      record={record}
                      onSaved={priorityWorkspace.refresh}
                    />

                    {/* STATUS MANAGEMENT */}
                    <div
                      style={{
                        marginTop: '18px',
                        paddingTop: '15px',
                        borderTop: '1px solid #e2e8f0',
                      }}
                    >
                      <label
                        htmlFor={`status-${record.complaint_id}`}
                        style={{
                          display: 'block',
                          fontWeight: '600',
                          marginBottom: '8px',
                        }}
                      >
                        Update Complaint Status
                      </label>

                      <div
                        style={{
                          display: 'flex',
                          gap: '10px',
                          flexWrap: 'wrap',
                        }}
                      >
                        <select
                          id={`status-${record.complaint_id}`}
                          value={selectedStatus}
                          onChange={(event) =>
                            handleStatusSelection(
                              record.complaint_id,
                              event.target.value
                            )
                          }
                          disabled={isUpdating}
                          style={{
                            flex: '1',
                            minWidth: '180px',
                            padding: '11px',
                            border: '1px solid #cbd5e1',
                            borderRadius: '8px',
                            background: '#ffffff',
                          }}
                        >
                          {STATUSES.map((status) => (
                            <option
                              key={status.value}
                              value={status.value}
                            >
                              {status.label}
                            </option>
                          ))}
                        </select>

                        <button
                          type="button"
                          className="submit-button"
                          disabled={
                            isUpdating ||
                            selectedStatus === record.status
                          }
                          onClick={() =>
                            updateComplaintStatus(record.complaint_id)
                          }
                          style={{
                            width: 'auto',
                            margin: 0,
                          }}
                        >
                          {isUpdating ? 'Updating...' : 'Update Status'}
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          ) : (
            <p className="empty-state">
              {isLoadingRecords
                ? 'Loading complaint records...'
                : records.length === 0
                  ? 'No complaint records found.'
                  : 'No complaints match your selected filters. Try changing or resetting your filters.'}
            </p>
          )}

          <p className="dashboard-note">
            Complaint records are retrieved from PostgreSQL.
            Status changes are saved through the authenticated FastAPI backend.
            Search and filters are applied to the records retrieved by the officer.
            AI results are generated on demand and require officer review. Location and photo intelligence are separate integrations.
          </p>
        </section>
      )}

      {/* FEEDBACK */}
      {message && (
        <div
          className="feedback-message"
          role="status"
          aria-live="polite"
        >
          {message}
        </div>
      )}

      {/* FOOTER */}
      <footer className="app-footer">
        <p>
          CivicPulse AI | CAT304 Group Project | Penang, Malaysia
        </p>
      </footer>
    </main>
  );
}

createRoot(document.getElementById('root')).render(<App />);
