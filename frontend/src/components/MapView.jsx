import React from 'react'
import { MapContainer, TileLayer, GeoJSON } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

export default function MapView({layers}){
  const center = [12.9716, 77.5946]
  return (
    <MapContainer center={center} zoom={11} style={{height:'100%', width:'100%'}}>
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {layers.trucks && <GeoJSON data={layers.trucks} style={() => ({color:'#0074D9'})} />}
      {layers.orders && <GeoJSON data={layers.orders} style={() => ({color:'#FF4136'})} />}
    </MapContainer>
  )
}
