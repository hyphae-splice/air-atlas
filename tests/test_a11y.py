import asyncio, json
from playwright.async_api import async_playwright
AXE=open('/tmp/vnu/node_modules/axe-core/axe.min.js').read()
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); out={}
        for name,cs in (('light','light'),('dark','dark')):
            ctx=await b.new_context(viewport={'width':1280,'height':900},color_scheme=cs); pg=await ctx.new_page()
            await pg.goto('http://localhost:8769/index.html'); await pg.wait_for_timeout(5000)
            await pg.add_script_tag(content=AXE)
            r=await pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','best-practice']}}).then(r=>r.violations.map(v=>({id:v.id,impact:v.impact,n:v.nodes.length,help:v.help,eg:v.nodes.slice(0,3).map(n=>n.target.join(' ')+' :: '+(n.failureSummary||'').split('\\n').slice(1,2).join(''))})))")
            out[name]=r; await ctx.close()
        print(json.dumps(out,indent=1,ensure_ascii=False)); await b.close()
asyncio.run(main())
