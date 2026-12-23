#!/usr/bin/env python3
"""Generate the FrancoCoco recipe site from data/recipes/*.json.

Usage:  python3 build.py
Writes index.html and recipes/<slug>.html. Standard library only.
"""
import glob, html, json, os, re, struct, subprocess, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
CATEGORIES = ["Appetizer", "Entree", "Salads", "Soup", "Sides", "Dessert", "Breakfast"]
SITE = "Franco &amp; Coco"
TAGLINE = "Recipes for a lifetime"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Lora:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">')

e = lambda s: html.escape(str(s), quote=True)

BASE = "https://francococo.com"
SITE_PLAIN = "Franco & Coco"
HOME_TITLE = "Franco & Coco \u00b7 Family Italian & Mediterranean Recipes"
HOME_DESC = ("Franco and Coco's library of favorite family recipes: Italian and Mediterranean dinners, "
             "soups, salads, sides and desserts.")
HOME_IMAGE = "assets/og/duck-a-lorange.jpg"  # 1200x630 share preview
SCHEMA_CATEGORY = {"Entree": "Main course", "Appetizer": "Appetizer", "Salads": "Salad", "Soup": "Soup",
                   "Sides": "Side dish", "Dessert": "Dessert", "Breakfast": "Breakfast"}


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


def head(title, prefix, extra=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
{extra}{FONTS}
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


def render_list(items, tag, ids=False):
    out, open_list, n = [], False, 0
    for it in items:
        if it.startswith("## "):
            if open_list:
                out.append(f"</{tag}>"); open_list = False
            out.append(f"<h3>{e(it[3:])}</h3>")
        else:
            if not open_list:
                out.append(f"<{tag}>"); open_list = True
            n += 1
            out.append(f'<li id="step-{n}">{mark_unclear(e(it))}</li>' if ids else f"<li>{mark_unclear(e(it))}</li>")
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


def jpeg_size(path):
    """Return (width, height) of a JPEG/PNG file, or None."""
    try:
        with open(path, "rb") as fh:
            d = fh.read()
        if d[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", d[16:24])
        i = 2
        while i < len(d):
            if d[i] != 0xFF:
                i += 1; continue
            m = d[i + 1]
            if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
                i += 2; continue
            ln = struct.unpack(">H", d[i + 2:i + 4])[0]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", d[i + 5:i + 9])
                return w, h
            i += 2 + ln
    except Exception:
        pass
    return None


def git_date(rel, first=False):
    """YYYY-MM-DD of the last (or first) commit touching a file; falls back to today."""
    cmd = ["git", "log", "--format=%cs"] + (["--diff-filter=A", "--follow"] if first else ["-1"]) + ["--", rel]
    try:
        out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=20).stdout.split()
        if out:
            return out[-1] if first else out[0]
    except Exception:
        pass
    return datetime.date.today().isoformat()


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"\[unclear[^\]]*\]", "", str(s))).strip()


def trim_text(s, limit):
    """Whole sentences up to limit chars; else cut at a word boundary with an ellipsis."""
    s = clean(s)
    if len(s) <= limit:
        return s
    sents = re.findall(r".+?(?:[.!?](?=\s|$)|$)", s)
    out = ""
    for sent in sents:
        if len((out + " " + sent).strip()) > limit:
            break
        out = (out + " " + sent).strip()
    if len(out) >= 60:
        return out
    cut = s[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:-")
    return cut + "\u2026"


def description(r, limit):
    intro = clean(r.get("intro", ""))
    if len(intro) < 70 and r.get("meta_description"):
        return trim_text(r["meta_description"], limit)
    if intro:
        return trim_text(intro, limit)
    if r.get("meta_description"):
        return trim_text(r["meta_description"], limit)
    return trim_text(f'{r["title"]}: a family recipe from Franco & Coco, with ingredients and step-by-step directions.', limit)


def iso_minutes(m):
    h, mm = divmod(int(m), 60)
    return "PT" + (f"{h}H" if h else "") + (f"{mm}M" if mm or not h else "")


def recipe_url(r):
    return f"{BASE}/recipes/{r['slug']}.html"


def image_url(r):
    return f"{BASE}/{r['image']}" if r.get("image") else None


def pinterest_media_url(r):
    """Tall Pinterest pin image (assets/pins/<slug>.jpg) when one exists, else the recipe photo."""
    pin_rel = f"assets/pins/{r['slug']}.jpg"
    if os.path.exists(os.path.join(ROOT, pin_rel)):
        return f"{BASE}/{pin_rel}"
    return image_url(r)


def recipe_jsonld(r):
    steps = r.get("steps", [])
    if not steps:
        return None  # no instructions yet: do not emit Recipe markup
    d = {"@context": "https://schema.org", "@type": "Recipe", "name": clean(r["title"])}
    if r.get("image"):
        d["image"] = [image_url(r)]
    d["description"] = description(r, 200)
    d["author"] = {"@type": "Person", "name": "Franco"}
    d["datePublished"] = git_date(f"data/recipes/{r['slug']}.json", first=True)
    d["dateModified"] = git_date(f"data/recipes/{r['slug']}.json")
    if SCHEMA_CATEGORY.get(r.get("category")):
        d["recipeCategory"] = SCHEMA_CATEGORY[r["category"]]
    if r.get("cuisine"):
        d["recipeCuisine"] = r["cuisine"]
    if r.get("keywords"):
        d["keywords"] = r["keywords"]
    for key, field in (("prep_min", "prepTime"), ("cook_min", "cookTime"), ("total_min", "totalTime")):
        if r.get(key):
            d[field] = iso_minutes(r[key])
    d["recipeIngredient"] = [clean(i) for i in r.get("ingredients", []) if not i.startswith("## ")]
    d["recipeInstructions"] = [{"@type": "HowToStep", "text": clean(t), "url": f"{recipe_url(r)}#step-{n}"}
                               for n, t in enumerate([t for t in steps if not t.startswith("## ")], 1)]
    return d


def jsonld_tag(d):
    txt = json.dumps(d, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{txt}\n</script>\n'


def seo_head(title, desc, url, image_rel, image_alt, og_type):
    """Description, canonical, robots, Open Graph and Twitter tags (all URLs absolute https://francococo.com/...)."""
    img = f"{BASE}/{image_rel}"
    size = jpeg_size(os.path.join(ROOT, image_rel))
    tags = [
        f'<meta name="description" content="{e(desc)}">',
        f'<link rel="canonical" href="{e(url)}">',
        '<meta name="robots" content="index,follow,max-image-preview:large">',
        '<meta name="theme-color" content="#b4532a">',
        f'<meta property="og:type" content="{og_type}">',
        f'<meta property="og:site_name" content="{e(SITE_PLAIN)}">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:description" content="{e(desc)}">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:image" content="{e(img)}">',
    ]
    if size:
        tags += [f'<meta property="og:image:width" content="{size[0]}">', f'<meta property="og:image:height" content="{size[1]}">']
    tags += [
        f'<meta property="og:image:alt" content="{e(image_alt)}">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{e(title)}">',
        f'<meta name="twitter:description" content="{e(desc)}">',
        f'<meta name="twitter:image" content="{e(img)}">',
    ]
    return "\n".join(tags) + "\n"


def share_buttons(r):
    """Plain links only (no third-party scripts); copy-link is a tiny same-page script."""
    from urllib.parse import quote
    url, title = recipe_url(r), clean(r["title"])
    q = lambda v: quote(v, safe="")
    links = []
    if r.get("image"):
        links.append(("Pinterest", f"https://www.pinterest.com/pin/create/button/?url={q(url)}&media={q(pinterest_media_url(r))}&description={q(title)}"))
    links += [("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={q(url)}"),
              ("X", f"https://twitter.com/intent/tweet?url={q(url)}&text={q(title)}"),
              ("Email", f"mailto:?subject={q(title)}&body={q('Check out this recipe: ' + url)}")]
    items = "".join(
        f'<a class="share-link" href="{e(h)}"' + ('' if n == "Email" else ' target="_blank" rel="noopener noreferrer"') + f'>{n}</a>'
        for n, h in links)
    return ('<div class="share no-print" aria-label="Share this recipe"><span class="share-label">Share:</span>'
            + items + f'<button type="button" class="share-link share-copy" data-url="{e(url)}" hidden>Copy link</button></div>')


SHARE_SCRIPT = """<script>
(function(){
  var b=document.querySelector('.share-copy'); if(!b||!navigator.clipboard||!navigator.clipboard.writeText) return;
  b.hidden=false;
  b.addEventListener('click',function(){
    navigator.clipboard.writeText(b.getAttribute('data-url')).then(function(){
      b.textContent='Link copied'; setTimeout(function(){b.textContent='Copy link';},2000);
    },function(){});
  });
})();
</script>"""


def recipe_page(r):
    p = "../"
    meta = []
    if r.get("category"): meta.append(f'<span class="pill">{e(r["category"])}</span>')
    if r.get("servings"): meta.append(f'<span>Serves {e(r["servings"])}</span>')
    if r.get("time"): meta.append(f'<span>{e(r["time"])}</span>')
    t = clean(r["title"])
    page_title = f"{t} Recipe \u00b7 {SITE_PLAIN}"
    if len(page_title) > 60:
        page_title = f"{t} \u00b7 {SITE_PLAIN}"
    desc = description(r, 155)
    og_rel = f"assets/og/{r['slug']}.jpg"
    if not os.path.exists(os.path.join(ROOT, og_rel)):
        og_rel = r.get("image")
    extra = seo_head(page_title, desc, recipe_url(r), og_rel, t, "article") if og_rel else ""
    ld = recipe_jsonld(r)
    if ld:
        extra += jsonld_tag(ld)
    parts = [head(e(page_title), p, extra), '<main class="recipe">',
             f'<p class="back no-print"><a href="{p}index.html">&larr; All recipes</a></p>',
             '<article>',
             f'<h1>{e(r["title"])}</h1>',
             rating_widget(r["slug"]),
             f'<div class="meta">{" ".join(meta)}</div>']
    if r.get("image"):
        parts.append(f'<img class="hero" src="{p}{e(r["image"])}" alt="{e(r["title"])}">')
    parts.append(share_buttons(r))
    if r.get("intro"):
        parts.append(f'<p class="intro">{mark_unclear(e(r["intro"]))}</p>')
    parts.append('<div class="cols">')
    parts.append('<section class="ingredients"><h2>Ingredients</h2>' + render_list(r.get("ingredients", []), "ul") + '</section>')
    steps = r.get("steps", [])
    parts.append('<section class="steps"><h2>Instructions</h2>' +
                 (render_list(steps, "ol", ids=True) if steps else '<p class="unclear">No instructions were included on the original page.</p>') +
                 '</section>')
    parts.append('</div>')
    if r.get("notes"):
        parts.append('<section class="notes"><h2>Notes</h2><ul>' + "".join(f"<li>{mark_unclear(e(n))}</li>" for n in r["notes"]) + '</ul></section>')
    if r.get("pdf"):
        parts.append(f'<p class="pdf no-print"><a href="{p}{e(r["pdf"])}">View the original recipe page (PDF)</a> &middot; <a href="#" onclick="window.print();return false;">Print this recipe</a></p>')
    parts.append('</article></main>')
    parts.append(RATING_SCRIPT)
    parts.append(SHARE_SCRIPT)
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
    home_extra = seo_head(HOME_TITLE, HOME_DESC, BASE + "/", HOME_IMAGE, "A festive plated duck dinner", "website")
    return head(e(HOME_TITLE), "", home_extra) + f'''<main class="home">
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


def write_robots_and_sitemap(recipes):
    with open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    urls = []
    for r in recipes:
        urls.append((recipe_url(r), git_date(f"data/recipes/{r['slug']}.json")))
    home_date = max([d for _, d in urls] + [git_date("build.py")])
    rows = [(BASE + "/", home_date)] + sorted(urls)
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, d in rows:
        xml.append(f"  <url><loc>{html.escape(loc)}</loc><lastmod>{d}</lastmod></url>")
    xml.append("</urlset>")
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(xml) + "\n")


def main():
    recipes = load()
    os.makedirs(os.path.join(ROOT, "recipes"), exist_ok=True)
    for r in recipes:
        with open(os.path.join(ROOT, "recipes", r["slug"] + ".html"), "w", encoding="utf-8") as fh:
            fh.write(recipe_page(r))
    with open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(index_page(recipes))
    write_robots_and_sitemap(recipes)
    print(f"Built {len(recipes)} recipes.")


if __name__ == "__main__":
    main()
