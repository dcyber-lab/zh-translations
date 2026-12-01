(function () {
  var root = document.documentElement;
  var btn = document.querySelector(".theme-toggle");

  function current() {
    return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
  }

  function setTheme(t) {
    root.setAttribute("data-theme", t);
    try { localStorage.setItem("theme", t); } catch (e) {}
    if (btn) {
      btn.setAttribute("aria-label", t === "dark" ? "切换到浅色模式" : "切换到深色模式");
      btn.setAttribute("title", t === "dark" ? "切换到浅色模式" : "切换到深色模式");
    }
  }

  if (btn) {
    btn.addEventListener("click", function () {
      setTheme(current() === "dark" ? "light" : "dark");
    });
    setTheme(current());
  }

  var bar = document.querySelector(".progress-bar");
  if (bar) {
    var update = function () {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var p = max > 0 ? Math.max(0, Math.min(100, (window.scrollY / max) * 100)) : 0;
      bar.style.width = p + "%";
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
  }

  var stickyLinks = document.querySelectorAll(".toc-sticky a[href^='#']");
  if (stickyLinks.length && "IntersectionObserver" in window) {
    var map = {};
    stickyLinks.forEach(function (a) {
      var id = a.getAttribute("href").slice(1);
      if (id) map[id] = a;
    });
    var currentId = null;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) currentId = entry.target.id;
      });
      if (currentId && map[currentId]) {
        stickyLinks.forEach(function (a) { a.classList.remove("is-active"); });
        map[currentId].classList.add("is-active");
      }
    }, { rootMargin: "-20% 0px -65% 0px", threshold: 0 });
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) io.observe(el);
    });
  }

  var sticky = document.querySelector(".toc-sticky");
  var topToc = document.querySelector("article .toc");
  if (sticky && topToc) {
    var syncSticky = function () {
      var bottom = topToc.getBoundingClientRect().bottom;
      sticky.classList.toggle("is-visible", bottom < 72);
    };
    syncSticky();
    window.addEventListener("scroll", syncSticky, { passive: true });
    window.addEventListener("resize", syncSticky);
  }

})();
