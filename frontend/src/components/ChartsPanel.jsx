import React from 'react'
import {Bar} from 'react-chartjs-2'
import {Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Legend} from 'chart.js'
ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend)

export default function ChartsPanel({data}){
  return (
    <div>
      {data.priority_counts && (
        <div style={{marginBottom:12}}>
          <h3>Priority Counts</h3>
          <Bar data={{labels:Object.keys(data.priority_counts), datasets:[{label:'count', data:Object.values(data.priority_counts), backgroundColor:'rgba(54,162,235,0.6)'}]}} />
        </div>
      )}

      {data.order_weight_hist && (
        <div style={{marginBottom:12}}>
          <h3>Order Weight Distribution</h3>
          <Bar data={{labels:data.order_weight_hist.bins.map(b=>b.toFixed?b.toFixed(0):b), datasets:[{label:'orders', data:data.order_weight_hist.counts, backgroundColor:'rgba(75,192,192,0.6)'}]}} />
        </div>
      )}
    </div>
  )
}
