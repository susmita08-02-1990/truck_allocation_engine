import React, {useEffect, useState} from 'react'
import {fetchEDA} from '../api'
import ChartsPanel from './ChartsPanel'
import MapView from './MapView'
import DrilldownPanel from './DrilldownPanel'

export default function EDADashboard(){
  const [summary, setSummary] = useState(null)
  const [charts, setCharts] = useState(null)
  const [mapLayers, setMapLayers] = useState(null)
  const [dq, setDQ] = useState(null)
  const [trucks, setTrucks] = useState(null)
  const [orders, setOrders] = useState(null)

  useEffect(()=>{
    fetchEDA('summary').then(setSummary).catch(()=>{})
    fetchEDA('charts').then(setCharts).catch(()=>{})
    fetchEDA('map-layers').then(setMapLayers).catch(()=>{})
    fetchEDA('data-quality').then(setDQ).catch(()=>{})
    // fetch cleaned records for drilldown
    import('../api').then(api=>{
      api.fetchTrucks().then(setTrucks).catch(()=>{})
      api.fetchOrders().then(setOrders).catch(()=>{})
    })
  }, [])

  return (
    <div style={{display:'grid', gridTemplateColumns:'1fr 1fr', gap:16, padding:16}}>
      <div>
        <section style={{background:'#fff', padding:12, borderRadius:6}}>
          <h2>Summary</h2>
          {summary ? <pre>{JSON.stringify(summary, null, 2)}</pre> : <p>Loading...</p>}
        </section>

        <section style={{marginTop:16}}>
          <h2>Data Quality</h2>
          {dq ? <pre>{JSON.stringify(dq, null, 2)}</pre> : <p>Loading...</p>}
        </section>

        <section style={{marginTop:16}}>
          <h2>Drilldown</h2>
          <DrilldownPanel trucks={trucks} orders={orders} />
        </section>

        <section style={{marginTop:16}}>
          <h2>Charts</h2>
          {charts ? <ChartsPanel data={charts} /> : <p>Loading charts...</p>}
        </section>
      </div>

      <div>
        <section style={{height: '75vh', background:'#fff', padding:8, borderRadius:6}}>
          <h2>Map</h2>
          {mapLayers ? <MapView layers={mapLayers} /> : <p>Loading map...</p>}
        </section>
      </div>
    </div>
  )
}
