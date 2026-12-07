
const API_BASE_URL = 'http://127.0.0.1:8000';
const TOKEN_KEY = 'civicpulse_access_token';

// --------------------------------------------------
// TOKEN MANAGEMENT
// --------------------------------------------------

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function logout() {
  localStorage.removeItem(TOKEN_KEY);
}

// --------------------------------------------------
// CENTRAL API REQUEST FUNCTION
// --------------------------------------------------

async function apiRequest(endpoint, options = {}, authenticated = true) {
  const headers = {
    ...(options.headers || {}),
  };

  if (authenticated) {
    const token = getToken();

    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
  }

  if (
    options.body &&
    !(options.body instanceof FormData) &&
    typeof options.body === 'object'
  ) {
    headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(options.body);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    if (response.status === 401 && authenticated) {
      logout();
    }

    throw new Error(
      result.detail || `Request failed with status ${response.status}.`
    );
  }

  return result;
}

// --------------------------------------------------
// RESIDENT REGISTRATION
// --------------------------------------------------

export async function registerResident(fullName, email, password) {
  const result = await apiRequest(
    '/api/auth/register',
    {
      method: 'POST',
      body: {
        full_name: fullName,
        email,
        password,
      },
    },
    false
  );

  if (result.access_token) {
    saveToken(result.access_token);
  }

  return result;
}

// --------------------------------------------------
// RESIDENT / OFFICER LOGIN
// --------------------------------------------------

export async function login(email, password) {
  const result = await apiRequest(
    '/api/auth/login',
    {
      method: 'POST',
      body: {
        email,
        password,
      },
    },
    false
  );

  if (result.access_token) {
    saveToken(result.access_token);
  }

  return result;
}

// --------------------------------------------------
// GET CURRENT LOGGED-IN USER
// --------------------------------------------------

export async function fetchCurrentUser() {
  return apiRequest('/api/auth/me');
}

// --------------------------------------------------
// COMPLAINT SUBMISSION
// --------------------------------------------------

export async function submitComplaint(formData) {
  return apiRequest('/api/complaints', {
    method: 'POST',
    body: formData,
  });
}

// --------------------------------------------------
// GET COMPLAINTS
// --------------------------------------------------

export async function fetchComplaints() {
  return apiRequest('/api/complaints');
}

// --------------------------------------------------
// GET ONE COMPLAINT
// --------------------------------------------------

export async function fetchComplaint(complaintId) {
  return apiRequest(`/api/complaints/${complaintId}`);
}

// --------------------------------------------------
// UPDATE COMPLAINT STATUS (OFFICER)
// --------------------------------------------------

export async function updateComplaintStatus(complaintId, status) {
  return apiRequest(
    `/api/complaints/${complaintId}/status`,
    {
      method: 'PATCH',
      body: { status },
    }
  );
}


// CIVICPULSE OFFICER INTELLIGENCE
export async function fetchComplaintIntelligence(complaintId, signal) {
  return apiRequest(`/api/officer-workspace/complaints/${encodeURIComponent(complaintId)}/analysis`, { method: 'POST', signal });
}

export async function fetchCivicHotspots(windowDays = 30, signal) {
  return apiRequest(`/api/intelligence/hotspots?window_days=${encodeURIComponent(windowDays)}`, { signal });
}

// Officer workspace (authenticated; no tokens in image URLs).
export async function fetchSavedComplaintIntelligence(complaintId, signal) {
  return apiRequest(`/api/officer-workspace/complaints/${encodeURIComponent(complaintId)}/analysis`, { signal });
}
export async function fetchSavedPriorityQueue(signal) {
  return apiRequest('/api/officer-workspace/priority-queue', { signal });
}
export async function fetchOfficerPhoto(complaintId, signal) {
  const token=getToken();
  if(!token) throw new Error('Please log in as an officer.');
  const response=await fetch(`${API_BASE_URL}/api/officer-workspace/complaints/${encodeURIComponent(complaintId)}/photo`, {headers:{Authorization:`Bearer ${token}`},signal,cache:'no-store'});
  if(!response.ok) {if(response.status===401) logout(); const body=await response.json().catch(()=>({}));throw new Error(body.detail||`Photo request failed (${response.status}).`);}
  return response.blob();
}
