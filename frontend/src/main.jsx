import React, {useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
function App(){
 const [portal,setPortal]=useState('resident');
 const [records,setRecords]=useState([]);
 const [message,setMessage]=useState('');
 async function load(){
  try {const response=await fetch('http://127.0.0.1:8000/api/complaints'); if(!response.ok) throw Error(); setRecords(await response.json()); setMessage('Synthetic demonstration records loaded.');}
  catch {setMessage('Cannot reach backend. Start FastAPI first.');}
 }
 return <main><header><h1>CivicPulse AI</h1><p>Community complaint intelligence — starter prototype</p></header><nav><button onClick={()=>{setPortal('resident');setMessage('')}}>Resident portal</button><button onClick={()=>{setPortal('officer');setMessage('')}}>Officer portal</button></nav>
 {portal==='resident'? <section><h2>Report a problem</h2><form onSubmit={e=>{e.preventDefault();setMessage('Starter only: submission and AI analysis are not implemented.')}}><label>Photo<input type="file" accept="image/*"/></label><label>Description<textarea required/></label><label>Latitude<input type="number" step="any" required/></label><label>Longitude<input type="number" step="any" required/></label><button>Preview submission</button></form></section>:<section><h2>Officer dashboard</h2><button onClick={load}>Load sample complaints</button><ul>{records.map(r=><li key={r.complaint_id}><strong>{r.category.replaceAll('_',' ')}</strong> — {r.description} ({r.status})</li>)}</ul><p>AI reports, maps, priority and recurrence: to be implemented.</p></section>}
 <p role="status">{message}</p></main>
}
createRoot(document.getElementById('root')).render(<App/>);
