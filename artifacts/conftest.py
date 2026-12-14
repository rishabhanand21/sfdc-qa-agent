import re
import pytest

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" and rep.failed:
        pg = item.funcargs.get("page")
        if pg is None:
            return
        name = re.sub(r"\W+", "_", item.name)
        try:
            pg.screenshot(path=f"/tmp/fail_{name}.png")
        except Exception:
            pass
        try:
            js = """() => { const vis = e => e.offsetParent !== null;
              const t = s => [...document.querySelectorAll(s)].filter(vis).map(e => (e.getAttribute('name')||'')+' | '+(e.getAttribute('title')||'')+' | '+(e.innerText||'').trim().slice(0,40)).slice(0,60).join('\\n');
              return 'BUTTONS\\n'+t('button')+'\\nLINKS\\n'+t('a[role=button], a[name]')+'\\nMENUITEMS\\n'+t('[role=menuitem]')+'\\nHEADINGS\\n'+t('h1, h2'); }"""
            info = pg.evaluate(js)
        except Exception as e:
            info = f"evaluate failed: {e}"
        with open(f"/tmp/diag_{name}.txt", "w") as f:
            f.write(f"URL: {pg.url}\n{info}\n")
