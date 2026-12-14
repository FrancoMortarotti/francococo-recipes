#!/usr/bin/env python3
"""Generate the FrancoCoco recipe site from data/recipes/*.json.

Usage:  python3 build.py
Writes index.html and recipes/<slug>.html. Standard library only.
"""
import glob, html, json, os

ROOT = os.path.dirname(os.path.abspath(__file__))
CATEGORIES = ["Appetizer", "Entree", "Salads", "Soup", "Sides", "Dessert", "Breakfast"]
SITE = "Franco &amp; Coco"
TAGLINE = "Recipes for a lifetime"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Lora:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">')

e = lambda s: html.escape(str(s), quote=True)


def load():
    recipes = []
    for f in glob.glob(os.path.join(ROOT, "data", "recipes", "*.json")):
        with open(f, encoding="utf-8") as fh:
            r = json.load(fh)
        r.setdefault("slug", os.path.splitext(os.path.basename(f))[0])
        recipes.append(r)
    cat = lambda r: CATEGORIES.index(r["category"]) if r["category"] in CATEGORIES else 99
    recipes.sort(key=lambda r: (cat(r), r.get("order", 999), r["title"]))
    return recipes


def head(title, prefix):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{FONTS}
<link rel="stylesheet" href="{prefix}style.css">
<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🍝</text></svg>">
</head>
<body>
<header class="site-header">
  <a class="brand" href="{prefix}index.html"><span class="brand-name">{SITE}</span><span class="brand-tag">{TAGLINE}</span></a>
</header>
"""


def footer(prefix):
    return f"""<footer class="site-footer">
  <p>Franco and Coco's library of favorite recipes &middot; <em>tutto finisce a tarallucci e vino</em></p>
  <p>&copy; 2026 Mortarotti</p>
</footer>
</body>
</html>
"""


def render_list(items, tag):
    out, open_list = [], False
    for it in items:
        if it.startswith("## "):
            if open_list:
                out.append(f"</{tag}>"); open_list = False
            out.append(f"<h3>{e(it[3:])}</h3>")
        else:
            if not open_list:
                out.append(f"<{tag}>"); open_list = True
            out.append(f"<li>{mark_unclear(e(it))}</li>")
    if open_list:
        out.append(f"</{tag}>")
    return "\n".join(out)


def mark_unclear(s):
    # highlight [unclear ...] markers
    import re
    return re.sub(r"\[(unclear[^\]]*)\]", r'<span class="unclear">[\1]</span>', s)


STAR_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M12 2.6l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.5l-5.9 3.1 1.2-6.5L2.5 9.5l6.6-.9z"/></svg>'


def rating_widget(slug):
    stars = "".join(
        f'<button type="button" class="rate-star" data-star="{i}" role="radio" aria-checked="false" '
        f'aria-label="{i} star{"s" if i > 1 else ""}" title="{i} star{"s" if i > 1 else ""}">{STAR_SVG}</button>'
        for i in range(1, 6))
    avg = ('<span class="avg-stars" aria-hidden="true"><span class="avg-bg">★★★★★</span>'
           '<span class="avg-fg">★★★★★</span></span>')
    return (f'<div class="rating no-print" data-rating="{e(slug)}">'
            f'<div class="rating-summary">{avg}<span class="rating-text" aria-live="polite"></span></div>'
            f'<div class="rating-input"><span class="rate-label">Rate:</span>'
            f'<span class="rate-stars" role="radiogroup" aria-label="Rate this recipe">{stars}</span>'
            f'<span class="rate-yours" aria-live="polite"></span></div>'
            '</div>')


RATING_SCRIPT = """<script>
(function(){
  var box=document.querySelector('.rating'); if(!box||!window.fetch) return;
  var slug=box.getAttribute('data-rating'), KEY='francococo-rating:'+slug;
  var API='https://abacus.jasoncameron.dev', NS='francococo';
  var avgBox=box.querySelector('.avg-stars'), fg=box.querySelector('.avg-fg'), text=box.querySelector('.rating-text');
  var stars=[].slice.call(box.querySelectorAll('.rate-star')), yours=box.querySelector('.rate-yours');
  var counts=null, mine=0, busy=false, down=false;
  try{ var v=parseInt(localStorage.getItem(KEY),10); if(v>=1&&v<=5) mine=v; }catch(e){}
  function req(op,star){
    var ctl=window.AbortController?new AbortController():null;
    var t=ctl?setTimeout(function(){ctl.abort();},8000):null;
    return fetch(API+'/'+op+'/'+NS+'/'+encodeURIComponent(slug+'-s'+star),{credentials:'omit',signal:ctl?ctl.signal:undefined})
      .then(function(res){
        if(t)clearTimeout(t);
        if(res.status===404&&op==='get') return 0;
        if(!res.ok) return null;
        return res.json().then(function(j){return (j&&typeof j.value==='number')?j.value:null;},function(){return null;});
      }).catch(function(){ if(t)clearTimeout(t); return null; });
  }
  function renderStars(hover){
    var fill=hover||mine;
    stars.forEach(function(b,i){
      b.classList.toggle('on',i<fill);
      b.setAttribute('aria-checked',(i+1===mine)?'true':'false');
      b.disabled=!!mine||busy;
    });
    box.classList.toggle('rated',!!mine);
    yours.textContent=mine?('Your rating: '+mine+' star'+(mine>1?'s':'')):'';
  }
  function renderSummary(){
    if(down){ avgBox.hidden=true; text.textContent='Ratings unavailable'; box.classList.add('down'); return; }
    box.classList.remove('down');
    if(!counts){ avgBox.hidden=true; text.textContent=''; return; }
    avgBox.hidden=false;
    var n=0,sum=0;
    for(var i=0;i<5;i++){ n+=counts[i]; sum+=(i+1)*counts[i]; }
    if(!n){ fg.style.width='0%'; text.textContent='No ratings yet'; return; }
    var avg=sum/n;
    fg.style.width=(avg/5*100).toFixed(1)+'%';
    text.textContent=avg.toFixed(1)+' ('+n+(n===1?' rating':' ratings')+')';
  }
  function load(){
    return Promise.all([1,2,3,4,5].map(function(s){return req('get',s);})).then(function(r){
      if(r.some(function(x){return x===null;})){ down=true; counts=null; }
      else { down=false; counts=r; }
      renderSummary();
    });
  }
  function preview(n){ if(!mine&&!busy) renderStars(n); }
  stars.forEach(function(b){
    var n=parseInt(b.getAttribute('data-star'),10);
    b.addEventListener('mouseenter',function(){preview(n);});
    b.addEventListener('focus',function(){preview(n);});
    b.addEventListener('click',function(){
      if(mine||busy) return;
      busy=true; renderStars(n);
      req('hit',n).then(function(val){
        busy=false;
        if(val===null){ renderStars(0); yours.textContent='Could not save your rating. Please try again.'; return; }
        mine=n; try{localStorage.setItem(KEY,String(n));}catch(e){}
        renderStars(0);
        if(counts){ counts[n-1]=Math.max(counts[n-1]+1,val); down=false; renderSummary(); }
        load();
      });
    });
  });
  var grp=box.querySelector('.rate-stars');
  grp.addEventListener('mouseleave',function(){preview(0);});
  grp.addEventListener('focusout',function(){preview(0);});
  renderStars(0); renderSummary();
  load();
})();
</script>"""


def recipe_page(r):
    p = "../"
    meta = []
    if r.get("category"): meta.append(f'<span class="pill">{e(r["category"])}</span>')
    if r.get("servings"): meta.append(f'<span>Serves {e(r["servings"])}</span>')
    if r.get("time"): meta.append(f'<span>{e(r["time"])}</span>')
    parts = [head(f'{e(r["title"])} · {SITE}', p), '<main class="recipe">',
             f'<p class="back no-print"><a href="{p}index.html">&larr; All recipes</a></p>',
             '<article>',
             f'<h1>{e(r["title"])}</h1>',
             rating_widget(r["slug"]),
             f'<div class="meta">{" ".join(meta)}</div>']
    if r.get("image"):
        parts.append(f'<img class="hero" src="{p}{e(r["image"])}" alt="{e(r["title"])}">')
    if r.get("intro"):
        parts.append(f'<p class="intro">{mark_unclear(e(r["intro"]))}</p>')
    parts.append('<div class="cols">')
    parts.append('<section class="ingredients"><h2>Ingredients</h2>' + render_list(r.get("ingredients", []), "ul") + '</section>')
    steps = r.get("steps", [])
    parts.append('<section class="steps"><h2>Instructions</h2>' +
                 (render_list(steps, "ol") if steps else '<p class="unclear">No instructions were included on the original page.</p>') +
                 '</section>')
    parts.append('</div>')
    if r.get("notes"):
        parts.append('<section class="notes"><h2>Notes</h2><ul>' + "".join(f"<li>{mark_unclear(e(n))}</li>" for n in r["notes"]) + '</ul></section>')
    if r.get("pdf"):
        parts.append(f'<p class="pdf no-print"><a href="{p}{e(r["pdf"])}">View the original recipe page (PDF)</a> &middot; <a href="#" onclick="window.print();return false;">Print this recipe</a></p>')
    parts.append('</article></main>')
    parts.append(RATING_SCRIPT)
    parts.append(footer(p))
    return "\n".join(parts)


def card_rating(slug):
    return (f'<div class="card-rating" data-slug="{e(slug)}">'
            '<span class="avg-stars" aria-hidden="true"><span class="avg-bg">&#9733;&#9733;&#9733;&#9733;&#9733;</span>'
            '<span class="avg-fg">&#9733;&#9733;&#9733;&#9733;&#9733;</span></span>'
            '<span class="card-rating-text">No ratings yet</span></div>')


def index_page(recipes):
    cats = [c for c in CATEGORIES if any(r["category"] == c for r in recipes)]
    btns = '<button class="chip active" data-cat="all">All</button>' + "".join(
        f'<button class="chip" data-cat="{e(c)}">{e(c)}</button>' for c in cats)
    cards = []
    for r in recipes:
        search = " ".join([r["title"], r["category"]] + [i for i in r.get("ingredients", []) if not i.startswith("## ")]).lower()
        img = f'<img src="{e(r["image"])}" alt="" loading="lazy">' if r.get("image") else '<div class="noimg">🍽️</div>'
        cards.append(f'''<a class="card" href="recipes/{e(r["slug"])}.html" data-cat="{e(r["category"])}" data-search="{e(search)}">
  <div class="thumb">{img}</div>
  <div class="card-body"><span class="pill">{e(r["category"])}</span><h2>{e(r["title"])}</h2>{card_rating(r["slug"])}</div>
</a>''')
    return head(f"{SITE} · Family Recipes", "") + f'''<main class="home">
<section class="welcome">
  <h1>Franco's Family Recipes</h1>
  <p class="lede">Franco and Coco's Library of Favorite Recipes</p>
  <p>And remember, &ldquo;<em>tutto finisce a tarallucci e vino</em>&rdquo;</p>
</section>
<div class="controls">
  <input id="q" type="search" placeholder="Search recipes or ingredients…" aria-label="Search recipes">
  <div class="chips" role="group" aria-label="Filter by category">{btns}</div>
</div>
<p id="count" class="count"></p>
<div class="grid" id="grid">
{chr(10).join(cards)}
</div>
<p id="empty" class="empty" hidden>No recipes match. Try another word.</p>
<p class="originals">Original site pages: <a href="pdfs/original-home-page.pdf">Home</a> &middot; <a href="pdfs/original-about-us.pdf">About Us</a> &middot; <a href="pdfs/original-gallery.pdf">Gallery</a></p>
</main>
<script>
(function(){{
  var q=document.getElementById('q'),cards=[].slice.call(document.querySelectorAll('.card')),
      chips=[].slice.call(document.querySelectorAll('.chip')),cat='all',
      count=document.getElementById('count'),empty=document.getElementById('empty');
  function apply(){{
    var t=q.value.trim().toLowerCase().split(/\\s+/).filter(Boolean),n=0;
    cards.forEach(function(c){{
      var ok=(cat==='all'||c.dataset.cat===cat)&&t.every(function(w){{return c.dataset.search.indexOf(w)>-1;}});
      c.hidden=!ok; if(ok)n++;
    }});
    count.textContent=n+(n===1?' recipe':' recipes'); empty.hidden=n>0;
  }}
  chips.forEach(function(b){{b.addEventListener('click',function(){{
    chips.forEach(function(x){{x.classList.remove('active');}}); b.classList.add('active'); cat=b.dataset.cat; apply();
  }});}});
  q.addEventListener('input',apply); apply();
}})();
(function(){{
  if(!window.fetch) return;
  fetch('ratings.json',{{cache:'no-cache'}}).then(function(res){{return res.ok?res.json():null;}}).then(function(data){{
    var r=(data&&data.ratings)||{{}};
    [].slice.call(document.querySelectorAll('.card-rating')).forEach(function(el){{
      var c=r[el.dataset.slug]; if(!c||c.length!==5) return;
      var n=0,sum=0;
      for(var i=0;i<5;i++){{ var v=+c[i]||0; n+=v; sum+=(i+1)*v; }}
      if(!n) return;
      var avg=sum/n;
      el.querySelector('.avg-fg').style.width=(avg/5*100).toFixed(1)+'%';
      el.querySelector('.card-rating-text').textContent=avg.toFixed(1)+' ('+n+')';
      el.setAttribute('aria-label','Rated '+avg.toFixed(1)+' out of 5 from '+n+(n===1?' rating':' ratings'));
      el.classList.add('has-ratings');
    }});
  }}).catch(function(){{}});
}})();
</script>
''' + footer("")


def main():
    recipes = load()
    os.makedirs(os.path.join(ROOT, "recipes"), exist_ok=True)
    for r in recipes:
        with open(os.path.join(ROOT, "recipes", r["slug"] + ".html"), "w", encoding="utf-8") as fh:
            fh.write(recipe_page(r))
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(index_page(recipes))
    print(f"Built {len(recipes)} recipes.")


if __name__ == "__main__":
    main()
