import {hash} from "./world.mjs"

const symbols={
 crest:"M12 1 21 9 12 23 3 9Z M12 1V23 M3 9H21 M7 9 12 5 17 9 12 16Z",
 group:"M2 20V18Q2 14 8 14T14 18V20Z M10 8a3.1 3.1 0 1 1-6.2 0a3.1 3.1 0 1 1 6.2 0 M14 5a3 3 0 1 1 0 6 M16 14Q22 14 22 18V20H17",
 hero:"M12 2 20 5V11Q19 19 12 22 5 19 4 11V5Z M12 6V17 M8 10H16",
 book:"M2 5Q7 3 12 6 17 3 22 5V20Q17 18 12 21 7 18 2 20Z M12 6V21 M5 9 9 10 M5 13 9 14 M15 10 19 9 M15 14 19 13",
 map:"M3 19 8 5 14 15 18 9 23 19Z M5 14 9 12 11 13 M16 5 20 3 M16 4 13 2 M15 17 17 19",
 scroll:"M6 4Q6 2 9 2H20Q22 2 22 5V8H18 M6 4V17 M18 17V5Q18 2 20 2 M18 17Q18 22 14 22H5Q2 22 2 17Z M9 7H15 M9 11H13",
 chest:"M3 11V6Q3 3 6 3H18Q21 3 21 6V11 M3 11H21V20H3Z M7 3V20 M17 3V20 M10 11V14H14V11",
 plus:"M12 5V19 M5 12H19",save:"M4 3H16L21 8V21H4Z M8 3V10H16V3 M9 21V15H16V21",
 undo:"M9 4 3 10 9 16 M4 10H14Q21 10 21 17V20",
 next:"M5 12H19 M13 6 19 12 13 18",back:"M19 12H5 M11 6 5 12 11 18",
 close:"M5 5 19 19 M19 5 5 19",menu:"M3 6H21 M3 12H21 M3 18H21",
 pen:"M4 20 5 15 17 3Q19 1 22 5L9 18Z M14 6 19 11 M4 20H20",
 star:"M12 2 15 8 22 9 17 14 18 21 12 18 6 21 7 14 2 9 9 8Z",
 clock:"M12 3a9 9 0 1 1 0 18a9 9 0 1 1 0-18 M12 7V12L16 14",
 check:"M4 12 10 18 20 6",down:"M12 3V16 M6 10 12 16 18 10 M4 18V21H20V18",
 copy:"M8 8H21V21H8Z M4 16H3V3H16V4",
 search:"M10 3a7 7 0 1 1 0 14a7 7 0 1 1 0-14 M15 15 21 21",
 sign:"M12 3V22 M3 5H17L21 8 17 11H3Z M19 13H7L3 16 7 19H19Z",
 lamp:"M9 3H15 M12 3V6 M8 6H16L20 11H4Z M6 11 7 20H17L18 11 M5 21H19 M12 14V17",
 link:"M11 7 14 4Q21 0 21 8L17 12 M13 17 10 20Q3 24 3 16L7 12 M8 16 16 8",
 pin:"M8 3H16L15 10 19 15H5L9 10Z M12 15V22",
 alert:"M12 2 23 21H1Z M12 9V14 M12 17V17.5",
 crown:"M2 6 7 11 12 4 17 11 22 6 19 18H5Z M6 21H18",
 compare:"M5 4H20 M15 1 20 4 15 7 M19 19H4 M9 16 4 19 9 22 M12 8V15",
 help:"M12 3a9 9 0 1 1 0 18a9 9 0 1 1 0-18 M9 9Q9 6 12 6Q15 6 15 9Q15 11 12 12V14 M12 17V17.5"
}
export const ico=(k,n=18)=>`<svg class="icon" aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${symbols[k]||symbols.crest}"/></svg>`

const dyes={
 human:["#304d55","#597f7f","#c69a68","#ebc295","#503833"],
 half:["#733e32","#b66442","#b77652","#ebba89","#763c26"],
 orc:["#604232","#986349","#936044","#cf8f5d","#44322a"],
 elf:["#224b3f","#598158","#b78c5d","#e9bb80","#443a22"],
 issar:["#294b5a","#518390","#638881","#9ac4b2","#203641"],
 dwarf:["#483b3f","#8f5451","#b77956","#e7ae7b","#57392d"],
 tull:["#55502a","#88904d","#af7249","#eaba82","#543722"]
}
export function portrait(h,size=""){
 const n=hash(h.name+"."+h.folk)
 const [dark,tone,skin,light,hair]=dyes[h.folk]
 const elf=h.folk==="elf",orc=h.folk==="orc",dwarf=h.folk==="dwarf",scale=h.folk==="issar",tull=h.folk==="tull"
 const beard=dwarf||!orc&&!scale&&!tull&&!elf&&h.folk!=="half"&&n%4===0
 const hood=elf||scale||["R","V","A","P"].includes(h.career)
 const hairband=hood||beard||n%3===0
 const silver=(h.began-h.birth>48&&h.folk==="human")
 const eye=scale?"#e9c055":elf?"#ffdb81":"#302a25"
 const x=orc?1.14:elf?.86:dwarf?1.08:1,y=tull?.89:elf?1.06:1
 const ink=silver?"#827266":hair
 const torso=`<path fill="${dark}" d="M-5 103 4 82 32 67 64 66 94 80 106 103Z"/>
 <path fill="${tone}" d="M2 97 9 84 32 70 48 94 75 71 94 86 76 81 63 95 59 103 30 103 26 86Z"/>
 <path fill="#d2a153" d="M13 82 33 70 49 90 76 71 89 80 75 76 49 96 32 75Z"/>`
 return `<svg class="portrait ${size}" aria-hidden="true" viewBox="0 0 100 100">
 <rect width="100" height="100" fill="${dark}"/>
 <circle cx="49" cy="50" r="44" fill="${tone}"/>
 <circle cx="49" cy="50" r="39" fill="none" stroke="#f8ce81" stroke-width="1"/>
 <circle cx="54" cy="42" r="32" fill="#ecc588"/>
 <path fill="#fff3cd" opacity=".55" d="M6 56H24L19 58Z M72 37 98 35 89 38Z M6 63H42L45 64Z"/>
 ${torso}
 <g transform="translate(50 74) scale(${x} ${y}) translate(-50 -74)">
 ${hood?`<path d="M12 76 24 29Q44 -4 68 19L84 71 61 85Z" fill="${dark}"/><path d="M13 76 25 29 44 14 28 39 22 72Z" fill="${tone}"/>`:""}
 <path fill="${ink}" d="M24 59 21 31 31 19 49 13 70 22 71 54 62 71 36 76Z"/>
 <path fill="${skin}" d="M36 58 34 71 49 82 65 70 61 55Z"/>
 <path fill="${light}" d="M34 28 53 21 67 27 68 39 72 48 68 50 66 61 57 70 44 67 32 55 28 38Z"/>
 <path fill="${skin}" d="M33 31 53 23 63 31 48 30 44 40 49 50 41 48 45 64 57 70 43 68 31 55Z"/>
 <path fill="${skin}" d="M59 38 62 46 67 50 57 51Z"/>
 <path fill="${ink}" d="M41 39 47 36 54 39 53 41 46 39Z M60 39 68 35 68 38 60 41Z"/>
 <path fill="#fff3d4" d="M44 42 53 42 52 45 48 45Z M61 42 67 41 66 44 62 44Z"/>
 <circle cx="50" cy="43" r="2" fill="${eye}"/><circle cx="65" cy="42.5" r="1.7" fill="${eye}"/>
 <path fill="${ink}" d="M51 56 65 55 59 58 54 58Z"/>
 <path fill="${skin}" d="M34 44 ${elf?"13 32 23 51":"25 41 25 49"} 35 56Z"/>
 ${elf?`<path fill="${ink}" d="M32 46 43 60 34 54Z M36 57 28 73 32 91 23 77 28 56Z"/><path stroke="#dbac5f" stroke-width="3" d="M23 70 32 73"/>`:""}
 ${scale?'<path fill="#45655b" d="M33 45 39 39 41 45 37 48Z M36 52 42 47 44 52 39 56Z M40 60 45 54 47 60 44 63Z M52 33 56 26 59 32 56 35Z"/>':""}
 ${beard?`<path fill="${ink}" d="M32 49 45 58 55 62 63 62 68 53 70 66 56 ${dwarf?91:77} 37 72Z M44 58 54 52 65 54 70 59 58 57Z"/><path fill="${skin}" d="M42 61 48 69 47 75Z M57 66 53 80 58 73Z"/>`:""}
 ${orc?'<path fill="#f3d9aa" d="M49 58 47 51 53 57Z M64 57 68 51 68 58Z"/>':""}
 <path fill="${ink}" d="M25 42 24 30 31 21 47 16 64 19 72 30 52 26 39 33 36 47 31 40Z"/>
 ${hood?`<path fill="${tone}" d="M23 35 31 20 47 13 68 20 73 30 65 23 46 20 30 33 23 66Z"/><path fill="#dfb470" d="M27 32 46 17 67 22 45 20Z"/>`:
 hairband?`<path fill="${tone}" d="M19 33 25 20 42 14 64 15 73 28 48 25Z"/><path fill="#d9a64e" d="M23 32 43 25 72 26 72 30 43 29 24 36Z"/>`:
 `<path fill="${ink}" d="M22 30 20 18 36 19 54 9 50 16 68 13 71 24 55 22 43 29Z"/>`}
 </g>
 <path fill="${dark}" d="M7 86 27 65 49 85 77 66 90 80 74 75 46 100 27 76Z"/>
 <path fill="#eaba69" d="M65 75 73 80 68 88 60 82Z"/><path fill="${dark}" d="M65 78 70 81 67 85 63 82Z"/>
 </svg>`
}

export function valley(){
 const wood=(x,y,n,gap,min,max,color)=>Array.from({length:n},(_,i)=>{
  const v=(hash(i+"trees"+x)%100)/100
  const p=x+i*gap
  const k=min+(max-min)*v
  const t=y+15*Math.sin(i/5)
  return `<path transform="translate(${p} ${t.toFixed(1)}) scale(${k.toFixed(2)})" fill="${color}" d="M0 0 -18 0 -9 -12 -16 -12 -6 -27 -12 -26 -4 -39 -8 -39 0 -61 8 -39 4 -39 13 -25 6 -27 17 -12 9 -12 19 0 2 0 2 7 -2 7 -2 0Z"/>`
 }).join("")
 return `<svg class="valley" viewBox="0 0 720 190" preserveAspectRatio="xMaxYMid slice" role="presentation" aria-hidden="true">
 <defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#5a8b86"/><stop offset=".58" stop-color="#e0b777"/><stop offset="1" stop-color="#f8d08c"/></linearGradient>
 <linearGradient id="fade"><stop stop-color="#153d3b"/><stop offset=".28" stop-color="#153d3b" stop-opacity="1"/><stop offset=".65" stop-color="#153d3b" stop-opacity="0"/></linearGradient></defs>
 <rect width="720" height="190" fill="url(#sky)"/>
 <circle cx="473" cy="73" r="44" fill="#ffe1a3"/>
 <circle cx="473" cy="73" r="50" stroke="#ffe0a6" stroke-width=".8" fill="none" opacity=".8"/>
 <path d="M309 44 380 36 451 43 490 40 565 45H309 M461 59 563 56 602 60H475 M410 70 477 68 431 72Z" fill="#ffdf9a" opacity=".7"/>
 <path d="M176 93 305 31 353 67 403 47 443 76 458 69 498 92 550 54 574 63 637 22 693 77 722 89V190H175Z" fill="#758d7e"/>
 <path d="M327 66 302 32 353 67 379 57 372 66 404 48 423 63 406 56 402 65 395 58 357 79Z M506 94 551 54 558 68 577 62 637 22 622 51 633 45 608 78 585 68 568 76 550 66Z" fill="#ebd2a7" opacity=".7"/>
 <path d="M180 87 259 48 337 84 368 80 428 103 467 103 500 117 578 84 673 52 722 75V190H180Z" fill="#52766b"/>
 <path d="M170 100 265 52 291 62 328 91 383 95 421 115 456 121 568 93 639 74 701 92H728V190H170Z" fill="#315959"/>
 <path d="M382 117 491 115Q466 128 570 134L570 190H320L459 155Q492 145 417 135L425 129 477 122Z" fill="#ceab71"/>
 <path d="M555 101 618 69 644 81 721 71V190H570L504 157 490 148 532 131 518 117Z" fill="#264944"/>
 <path fill="#244b46" d="M337 104V75H367V54H380V75H389V61H401V76H411V54H426V93H438V116Z"/>
 <path fill="#193e3e" d="M361 55 374 31 385 55Z M380 64 395 43 407 64Z M405 56 419 27 433 56Z M333 76 352 54 368 76Z"/>
 <path d="M420 32V10 M375 36V17" stroke="#153c37" stroke-width="2"/>
 <path d="M420 12Q437 6 451 14L438 15 437 20 420 18Z M375 18 397 21 375 26Z" fill="#ba682b"/>
 <path d="M371 62H374V68H371Z M393 69H396V75H393Z M416 61H420V67H416Z M420 78H424V84H420Z" fill="#f3c981"/>
 <path d="M170 109 316 86 354 90 366 103 398 101 439 106 451 118 407 134 374 145 427 156 336 190H170Z" fill="#1e4542"/>
 ${wood(500,129,20,10,.24,.8,"#1d4540")}
 <path d="M508 156 598 119 635 136 720 117V190H430Z" fill="#153b39"/>
 ${wood(246,134,19,9,.33,.79,"#143936")}
 ${wood(544,174,18,11,.62,2.1,"#112e2c")}
 <path d="M277 167 330 138 391 146 435 168 544 168 642 147 732 153V190H235Z" fill="#112e2c"/>
 <g stroke="#edba71" stroke-width="1" fill="#9e5429">
 <path d="M516 178 539 141 571 147 600 178H558Z"/><path d="M516 178 539 141 561 178Z" fill="#f6bf66"/>
 <path d="M531 178 539 152 551 178Z" fill="#28403a"/>
 <path d="M540 133 526 176 M565 178 539 137 M573 141 608 178"/>
 </g>
 <path d="M505 181 513 169 516 179 520 161 524 179 527 176 531 183Z" fill="#ffc360"/>
 <path d="M472 89q6 -5 11 0 1 -6 9 -5 M524 38q6 -4 10 1 4 -6 9 -5 M558 24q5 -2 9 2 2 -5 7 -3" fill="none" stroke="#294846" stroke-width="1.5"/>
 <rect width="720" height="190" fill="url(#fade)"/></svg>`
}
