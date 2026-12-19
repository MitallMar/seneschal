import {readFileSync} from 'node:fs'
const parts=['fields','book','expedition','market','passage','dara','years','lab']
export const source=parts.map(p=>readFileSync(new URL(p+'.js',import.meta.url),'utf8')).join('\n')
export const lab=Function('"use strict";\n'+source+';return {newLab,publicView,command,serialize,reopen,years,audition,terrain,observe,condition,roll,REQUEST,MAPS,TIERS,MISTAKES,INKS,JOBS,POLICIES_YEARS,SKILLS,PRESSURES,anomalies,anchors,ROUTES,BASE,DAY,YEAR}')()
