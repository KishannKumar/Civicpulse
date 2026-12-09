import React, {useEffect, useRef, useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import './location-picker.css';
const bounds = [[5.0,100.0],[5.7,100.7]];
const inside = (lat,lng) => Number.isFinite(lat) && Number.isFinite(lng) && lat>=5 && lat<=5.7 && lng>=100 && lng<=100.7;
export default function LocationPicker({value,onChange}) {
  const el=useRef(null), map=useRef(null), marker=useRef(null), latest=useRef(value), change=useRef(onChange);
  const [error,setError]=useState('');
  latest.current=value; change.current=onChange;
  function select(lat,lng) {
    if (!inside(lat,lng)) {setError('Select a location within the Penang map area.');return;}
    setError('');
    change.current({latitude:+lat.toFixed(6),longitude:+lng.toFixed(6),address:'',region:'',council:''});
  }
  useEffect(()=>{
    const m=L.map(el.current,{maxBounds:bounds,maxBoundsViscosity:1,minZoom:10}).setView([5.36,100.36],11);
    map.current=m;
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(m);
    m.on('click',e=>select(e.latlng.lat,e.latlng.lng));
    return ()=>{m.remove();map.current=null;marker.current=null;};
  },[]);
  useEffect(()=>{
    if(!map.current)return;
    if(!value){if(marker.current){marker.current.remove();marker.current=null;}return;}
    const point=[value.latitude,value.longitude];
    if(marker.current)marker.current.setLatLng(point);
    else marker.current=L.circleMarker(point,{radius:9,color:'#174c85',fillOpacity:.8}).addTo(map.current);
  },[value]);
  function locate(){
    if(!navigator.geolocation){setError('Geolocation unavailable. Select the map manually.');return;}
    navigator.geolocation.getCurrentPosition(p=>{if(!map.current)return;const {latitude,longitude}=p.coords;select(latitude,longitude);if(inside(latitude,longitude))map.current.setView([latitude,longitude],16);},()=>setError('Location unavailable or permission denied. Select the map manually.'),{timeout:10000,enableHighAccuracy:true});
  }
  return <div className="form-group cp-location">
    <label>Problem Location *</label><p>Click the map at the problem location, or use your current location if you are at the site.</p>
    <button type="button" className="nav-button" onClick={locate}>Use current location</button>
    <div ref={el} className="cp-location-map" aria-label="Penang location selection map"/>
    {error&&<p role="alert">{error}</p>}
    {value ? <><p>Coordinates: {value.latitude}, {value.longitude}</p>
      <label htmlFor="cp-address">Street / landmark *</label><input id="cp-address" required value={value.address} onChange={e=>onChange({...value,address:e.target.value})} maxLength={500}/>
      <label htmlFor="cp-region">Confirm region *</label><select id="cp-region" required value={value.region} onChange={e=>onChange({...value,region:e.target.value,council:e.target.value==='island'?'MBPP':e.target.value==='mainland'?'MBSP':''})}><option value="">Choose region</option><option value="island">Penang Island</option><option value="mainland">Penang Mainland</option></select>
      <p>Council: {value.council||'Select region'}</p></>:<p>No location selected.</p>}
    <small>Region is resident-confirmed, not an official boundary lookup. Officers must verify jurisdiction. Map requires internet.</small>
  </div>;
}
