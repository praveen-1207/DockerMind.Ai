import { FileCode2, GitBranch } from 'lucide-react';

function Container({ y, red = false }: {y: number; red?: boolean}) {
  const stroke = red ? '#980e14' : '#77797d';
  const rib = red ? '#b61119' : '#b6b7ba';
  return (
    <g transform={`translate(230 ${y})`} stroke={stroke} strokeWidth="1.2" strokeLinejoin="round">
      <path d="M-82 18 14 -19 82 6 -14 43Z" fill={red ? '#ff5255' : '#fff'}/>
      <path d="M-82 18 -14 43V79L-82 54Z" fill={red ? '#be0f1a' : '#d7d9dc'}/>
      <path d="M-14 43 82 6V42L-14 79Z" fill={red ? '#e32229' : '#f4f5f6'}/>
      <g transform="matrix(1 -.385 0 1 -14 43)">
        <path d="M2 3H94M2 33H94" stroke={rib}/>
        {Array.from({length: 14}, (_, i) => (
          <g key={i} transform={`translate(${6 + i*6.45},6)`}>
            <path d="M0 24V0" stroke={rib} strokeWidth="2.8"/>
            <path d="M1 24V0" stroke={red ? '#fa4c4e' : 'white'} strokeWidth="1.5"/>
          </g>
        ))}
      </g>
      <g transform="matrix(1 .368 0 1 -82 18)">
        <path d="M4 4H64V32H4ZM34 4V32" fill="none"/>
        {[10,27,41,58].map(x => <path key={x} d={`M${x} 3V33`} stroke={red ? '#ff9093' : '#fff'} strokeWidth="2"/>)}
        <path d="M21 19H30M38 19H47" strokeWidth="2"/>
      </g>
      {Array.from({length: 13}, (_, i) => <path key={i} d={`M${-69+i*6.6} ${17-i*2.54}l55 20`} stroke={red ? '#ff8585' : '#c9cbce'}/>)}
    </g>
  );
}

export function ContainerMark() {
  return (
    <svg className="container-art" viewBox="0 0 460 164" fill="none" aria-hidden="true">
      <path d="M126 117 240 72 334 107 217 154Z" fill="#000" opacity=".055"/>
      <path d="M73 84H106L137 53H180M278 108H326L352 82H387" stroke="#96989c" strokeDasharray="4 4"/>
      <path d="M124 20h10m-5-5v10M331 35h10m-5-5v10M84 129h8m-4-4v8M369 128h8m-4-4v8" stroke="#bfc1c4"/>
      <g stroke="#d5d6da" fill="#fff">
        <rect x="32" y="63" width="41" height="41" rx="11"/>
        <rect x="387" y="62" width="41" height="41" rx="11"/>
      </g>
      <GitBranch x={42} y={73} size={21} strokeWidth={1.7} color="#45464b"/>
      <FileCode2 x={397} y={72} size={21} strokeWidth={1.7} color="#45464b"/>
      <circle cx="106" cy="84" r="3" fill="#d71920"/><circle cx="352" cy="82" r="3" fill="#d71920"/>
      <Container y={68}/>
      <Container y={23} red/>
    </svg>
  );
}
