import React, {useState} from 'react'

export default function DrilldownPanel({trucks, orders}){
  const [selected, setSelected] = useState(null)
  const [mode, setMode] = useState('orders')

  const items = mode === 'orders' ? (orders || []) : (trucks || [])

  return (
    <div style={{display:'flex', gap:12}}>
      <div style={{width:220, maxHeight:300, overflow:'auto', background:'#f9fafb', padding:8}}>
        <div style={{display:'flex', gap:8}}>
          <button onClick={()=>setMode('orders')} style={{flex:1}}>Orders</button>
          <button onClick={()=>setMode('trucks')} style={{flex:1}}>Trucks</button>
        </div>
        <ul style={{listStyle:'none', padding:0, marginTop:8}}>
          {items.map(it=> (
            <li key={(it.order_id||it.truck_id)} style={{padding:6, borderBottom:'1px solid #eee', cursor:'pointer'}} onClick={()=>setSelected(it)}>
              <strong>{it.order_id || it.truck_id}</strong>
              <div style={{fontSize:12, color:'#666'}}>{it.weight_kg ? `${it.weight_kg}kg` : it.capacity_kg ? `${it.capacity_kg}kg` : ''}</div>
            </li>
          ))}
        </ul>
      </div>

      <div style={{flex:1, background:'#fff', padding:12, borderRadius:6, maxHeight:300, overflow:'auto'}}>
        {selected ? (
          <div>
            <h3>{selected.order_id || selected.truck_id}</h3>
            <pre style={{whiteSpace:'pre-wrap', fontSize:12}}>{JSON.stringify(selected, null, 2)}</pre>
          </div>
        ) : (
          <p>Select an item to inspect QA flags and details.</p>
        )}
      </div>
    </div>
  )
}
