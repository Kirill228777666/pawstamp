import {useState} from 'react';
import {estimate} from '../shared/estimate.mjs';
import {ringgit} from '../shared/ledger.mjs';
import type {L} from './text';
export function Planner({l}:{l:L}){
  const [gifts,setGifts]=useState(20),[amount,setAmount]=useState(20);
  const [cap,setCap]=useState(0),[cost,setCost]=useState(40);
  const d=estimate(gifts,amount*100,cap*100,cost*100);
  const rows=[
    {name:l('Donors per 1,000 visitors','Penderma bagi 1,000 pelawat'),value:gifts,on:setGifts,
      caption:gifts+' ('+(gifts/10).toFixed(1)+'%)',lo:0,hi:100,step:1},
    {name:l('Gift per donor','Sumbangan setiap penderma'),value:amount,on:setAmount,caption:ringgit(amount*100,false),lo:5,hi:100,step:5},
    {name:l('Sponsor budget','Bajet penaja'),value:cap,on:setCap,caption:ringgit(cap*100,false),lo:0,hi:500,step:10},
    {name:l('Monthly overhead','Kos bulanan'),value:cost,on:setCost,caption:ringgit(cost*100,false),lo:0,hi:500,step:5}
  ];
  return <details className="detail planner">
    <summary>{l('Plan a campaign budget','Rancang bajet kempen')}</summary>
    <p>{l('Try a monthly scenario. These assumptions are separate from the demo ledger. No donations have been collected.',
     'Cuba senario bulanan. Anggaran ini berasingan daripada lejar demo. Tiada sumbangan telah dikutip.')}</p>
    <div className="planning-grid">
      <div>
        {rows.map(r=><label key={r.name}>
          <span>{r.name} <strong>{r.caption}</strong></span>
          <input type="range" min={r.lo} max={r.hi} step={r.step} value={r.value} aria-label={r.name}
            aria-valuetext={r.caption} onChange={e=>r.on(Number(e.target.value))}/>
        </label>)}
      </div>
      <dl className="money" aria-live="polite" aria-atomic="true">
        <div><dt>{l('Gifts','Sumbangan')}</dt><dd>{ringgit(d.gross)}</dd></div>
        <div><dt>{l('Card fees','Fi kad')}</dt><dd>− {ringgit(d.fees)}</dd></div>
        <div><dt>{l('Match used','Padanan digunakan')}</dt><dd>+ {ringgit(d.match)}</dd></div>
        <div><dt>{l('For the fund','Untuk dana')}</dt><dd>{ringgit(d.available)}</dd></div>
        <div className="net"><dt>{l('After costs','Selepas kos')}</dt><dd>{d.balance<0?'− ':''}{ringgit(Math.abs(d.balance))}</dd></div>
      </dl>
    </div>
    <p>{l('Gifts needed to cover overhead without a sponsor','Sumbangan diperlukan untuk menampung kos tanpa penaja')} · <strong>{d.breakEven}</strong></p>
    <p>{l('One settled domestic card gift per donor. Fee estimate of 3% + RM 1 each. Up to RM 10 matched per gift until the budget runs out. Include staff and hosting in overhead. Refunds and acquisition costs are excluded.',
    'Satu sumbangan kad domestik berjaya bagi setiap penderma. Anggaran fi 3% + RM 1 setiap kali. Padanan sehingga RM 10 bagi setiap sumbangan sehingga bajet habis. Masukkan kos staf dan pengehosan. Bayaran balik dan kos menarik penderma tidak dikira.')}</p>
  </details>;
}
