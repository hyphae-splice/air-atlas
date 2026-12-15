const fs=require('fs'),{topology}=require('topojson-server'),{presimplify,simplify,quantile,filterWeight}=require('topojson-simplify');
// 15 Dec 2026: keep 30 % of points (was 6 %): the city pages open at ~160 km, where 6 % drew Tokyo Bay as straight lines
const g=JSON.parse(fs.readFileSync('ea.geojson'));
for(const [q,p] of [[1e5,0.3]]){let t=topology({ne_50m_admin0:g},q);t=presimplify(t);t=simplify(t,quantile(t,p));const s=JSON.stringify(t);console.log(q,p,s.length);if(q===1e5)fs.writeFileSync(process.argv[2],s)}
