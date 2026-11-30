// Fixed iztro 2.6.2 reference export. See chart-conventions.md for aligned settings
// and the deliberate, documented intraday Lichun disagreement.
global.self=globalThis;
try {
  const {astro}=require(require('path').resolve(process.argv[2]));
  astro.config({yearDivide:'exact',horoscopeDivide:'exact',dayDivide:'forward'});
  const fs=require('fs');
  const cases = [['2001-06-16 12:40','male'],['2001-06-16 23:40','male'],['2005-06-16 08:00','female'],['1990-06-15 08:20','female'],['2000-01-01 00:00','female'],['2024-02-03 23:00','male'],['2024-02-04 10:00','female'],['2023-04-05 14:00','male']];
  for(let year=2000;year<2010;year++)for(let h=0;h<24;h+=2){
    cases.push([`${year}-06-16 ${String(h).padStart(2,'0')}:20`,year%2?'female':'male']);
  }
  const results=cases.map(([birth,gender])=>{
    const a=astro.bySolar(birth.slice(0,10),Math.floor((Number(birth.slice(11,13))+1)/2),gender==='male'?'男':'女',false,'zh-CN');
    return {birth,gender,pillars:a.chineseDate.split(' '),ming:a.earthlyBranchOfSoulPalace,shen:a.earthlyBranchOfBodyPalace,ju:a.fiveElementsClass,
      palaces:Object.fromEntries(a.palaces.map(p=>[p.earthlyBranch,{gong:p.name,stars:p.majorStars.filter(s=>s.type==='major').map(s=>s.name).sort(),brightness:Object.fromEntries(p.majorStars.filter(s=>s.type==='major').map(s=>[s.name,s.brightness])),all_stars:[...p.majorStars,...p.minorStars,...p.adjectiveStars].map(s=>({name:s.name,mutagen:s.mutagen||''}))}]))};
  });
  fs.writeFileSync(process.argv[3],JSON.stringify(results,null,2));
  console.log('Independent cases: '+results.length);
}catch(e){console.error(e.message);process.exit(1)}
