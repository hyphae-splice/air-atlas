const fs=require('fs'),{topology}=require('topojson-server'),{presimplify,simplify,quantile,filterWeight}=require('topojson-simplify');
const g=JSON.parse(fs.readFileSync('ea.geojson'));
for(const [q,p] of [[1e5,0.06]]){let t=topology({ne_50m_admin0:g},q);t=presimplify(t);t=simplify(t,quantile(t,p));const s=JSON.stringify(t);console.log(q,p,s.length);if(q===1e5)fs.writeFileSync(process.argv[2],s)}
