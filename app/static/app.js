// Interaction layer: hero match counter, scroll-filled "how it works" line,
// 3D tilt on tags and cards, scroll reveal and count-up numbers.
// Everything is skipped when the visitor's system asks for reduced motion.
(function () {
  "use strict";
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia("(pointer: fine)").matches;

  function countUp(node, target, duration, suffix) {
    var start = null;
    function step(ts) {
      if (start === null) start = ts;
      var t = Math.min((ts - start) / duration, 1);
      var eased = 1 - Math.pow(1 - t, 3);
      node.textContent = String(Math.round(target * eased)) + (suffix || "");
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  // 0. Background dot network: dots drift, link up when close, and move away from the mouse
  var net = document.querySelector(".bg-net");
  if (net && net.getContext) {
    var ctx = net.getContext("2d");
    var dots = [], W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
    var mouse = { x: -9999, y: -9999 };
    var LINK = 140;
    function sizeNet() {
      W = window.innerWidth; H = window.innerHeight;
      net.width = W * dpr; net.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = Math.round(Math.min(90, (W * H) / 16000));
      dots = [];
      for (var i = 0; i < count; i++) {
        dots.push({
          x: Math.random() * W, y: Math.random() * H,
          vx: (Math.random() - 0.5) * 0.35, vy: (Math.random() - 0.5) * 0.35,
          r: 1.2 + Math.random() * 1.8,
          c: i % 5 === 0 ? "242, 194, 48" : (i % 2 ? "44, 140, 124" : "91, 108, 255")
        });
      }
    }
    function drawNet() {
      ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < dots.length; i++) {
        var a = dots[i];
        if (!reduce) {
          // gentle push away from the mouse
          var mx = a.x - mouse.x, my = a.y - mouse.y, md = Math.sqrt(mx * mx + my * my);
          if (md < 120 && md > 0.1) { a.vx += (mx / md) * 0.06; a.vy += (my / md) * 0.06; }
          a.vx *= 0.99; a.vy *= 0.99;
          var sp = Math.sqrt(a.vx * a.vx + a.vy * a.vy);
          if (sp < 0.12) { a.vx += (Math.random() - 0.5) * 0.05; a.vy += (Math.random() - 0.5) * 0.05; }
          a.x += a.vx; a.y += a.vy;
          if (a.x < -10) a.x = W + 10; if (a.x > W + 10) a.x = -10;
          if (a.y < -10) a.y = H + 10; if (a.y > H + 10) a.y = -10;
        }
        for (var j = i + 1; j < dots.length; j++) {
          var b = dots[j], dx = a.x - b.x, dy = a.y - b.y, d = dx * dx + dy * dy;
          if (d < LINK * LINK) {
            var alpha = (1 - Math.sqrt(d) / LINK) * 0.22;
            ctx.strokeStyle = "rgba(44, 140, 124, " + alpha.toFixed(3) + ")";
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }
        }
        ctx.fillStyle = "rgba(" + a.c + ", .55)";
        ctx.beginPath(); ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2); ctx.fill();
      }
    }
    function loopNet() {
      if (!document.hidden) drawNet();
      requestAnimationFrame(loopNet);
    }
    sizeNet();
    window.addEventListener("resize", sizeNet);
    window.addEventListener("pointermove", function (e) { mouse.x = e.clientX; mouse.y = e.clientY; }, { passive: true });
    window.addEventListener("pointerleave", function () { mouse.x = -9999; mouse.y = -9999; });
    if (reduce) drawNet(); else loopNet();
  }

  // 1. Hero scene: the match score counts 0 -> 100 each time the badge pops in.
  //    The CSS animation loops every 9 s and the badge appears at 38-44 %.
  var score = document.querySelector(".hv-score [data-count-to]");
  if (score && !reduce) {
    var target = parseInt(score.getAttribute("data-count-to"), 10) || 100;
    var cycle = 9000;
    var badgeAt = cycle * 0.38;
    function runCycle() {
      score.textContent = "0";
      setTimeout(function () { countUp(score, target, 900); }, badgeAt);
    }
    runCycle();
    setInterval(runCycle, cycle);
  }

  // 2. "How it works": the line fills and the dots light up as you scroll
  var flow = document.querySelector(".flow");
  if (flow) {
    var steps = flow.querySelectorAll(".flow-step");
    function updateFlow() {
      var r = flow.getBoundingClientRect();
      var vh = window.innerHeight;
      // 0 when the line enters the lower part of the screen, 1 when it reaches the upper third
      var p = (vh * 0.85 - r.top) / (vh * 0.5);
      p = Math.max(0, Math.min(1, p));
      if (reduce) p = 1;
      flow.style.setProperty("--p", p.toFixed(3));
      steps.forEach(function (s, i) {
        s.classList.toggle("done", p >= (i + 0.2) / steps.length);
      });
    }
    updateFlow();
    window.addEventListener("scroll", updateFlow, { passive: true });
    window.addEventListener("resize", updateFlow);
  }

  // 3. 3D tilt toward the mouse on tags and match cards
  if (!reduce && finePointer) {
    document.querySelectorAll(".tag, .match").forEach(function (el) {
      var max = el.classList.contains("tag-big") ? 5 : 9;
      el.addEventListener("pointermove", function (e) {
        var r = el.getBoundingClientRect();
        var px = (e.clientX - r.left) / r.width - 0.5;
        var py = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = "perspective(900px) rotateX(" + (-py * max).toFixed(2) + "deg) rotateY(" +
          (px * max).toFixed(2) + "deg) translateY(-6px)";
        el.style.filter = "drop-shadow(0 18px 22px rgba(17, 21, 34, .22))";
      });
      el.addEventListener("pointerleave", function () {
        el.style.transform = "";
        el.style.filter = "";
      });
    });
  }

  // 4. Reveal sections and rows as they scroll into view
  if (!reduce && "IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.15 });
    document.querySelectorAll(".how2 h2, .flow-step, .recent .section-head, .x-stat, .x-faq h2, .x-faq details, .x-band, tbody tr").forEach(function (el, i) {
      el.classList.add("reveal");
      el.style.transitionDelay = (i % 5) * 70 + "ms";
      io.observe(el);
    });
  }

  // 4b. Home stats count up when they scroll into view
  var counters = document.querySelectorAll("[data-count]");
  if (counters.length && !reduce && "IntersectionObserver" in window) {
    var co = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        var to = parseInt(el.textContent, 10) || 0;
        if (to > 0) { el.textContent = "0"; countUp(el, to, 1100); }
        co.unobserve(el);
      });
    }, { threshold: 0.5 });
    counters.forEach(function (el) { co.observe(el); });
  }

  // 4b2. Navigation: shadow on scroll, mobile menu toggle
  var nav = document.querySelector("[data-nav]");
  if (nav) {
    var toggle = nav.querySelector(".nav2-toggle");
    var setScrolled = function () { nav.classList.toggle("is-scrolled", window.scrollY > 10); };
    setScrolled();
    window.addEventListener("scroll", setScrolled, { passive: true });
    var setOpen = function (open) {
      nav.classList.toggle("is-open", open);
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    };
    toggle.addEventListener("click", function () { setOpen(!nav.classList.contains("is-open")); });
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") setOpen(false); });
    document.addEventListener("click", function (e) { if (!nav.contains(e.target)) setOpen(false); });
  }

  // 4c. Back-to-top button appears after scrolling
  var toTop = document.querySelector(".to-top");
  if (toTop) {
    var onScroll = function () { toTop.classList.toggle("show", window.scrollY > 500); };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // 5. Count-up numbers on the security desk
  if (!reduce) {
    document.querySelectorAll(".stats dd").forEach(function (dd) {
      var textNode = dd.firstChild;
      if (!textNode || textNode.nodeType !== 3) return;
      var target = parseInt(textNode.nodeValue, 10);
      if (isNaN(target) || target === 0) return;
      var start = null;
      function step(ts) {
        if (start === null) start = ts;
        var t = Math.min((ts - start) / 900, 1);
        textNode.nodeValue = String(Math.round(target * (1 - Math.pow(1 - t, 3)))) + " ";
        if (t < 1) requestAnimationFrame(step);
      }
      textNode.nodeValue = "0 ";
      requestAnimationFrame(step);
    });
  }
})();
