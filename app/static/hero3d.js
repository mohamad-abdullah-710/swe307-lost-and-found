// 3D hero: glossy lost items floating in space (Three.js, loaded from a CDN).
// If WebGL or the CDN is not available, the page simply shows the hero without the scene.
import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const host = document.querySelector("[data-hero3d]");
if (host) start(host);

function start(host) {
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch (e) {
    return; // no WebGL: keep the plain hero
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  host.appendChild(renderer.domElement);
  host.classList.add("is-live");

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  camera.position.set(0, 0, 11);

  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(4, 6, 8);
  scene.add(key);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xcfe3df, 0.6));

  const world = new THREE.Group();
  scene.add(world);

  // ---------- materials ----------
  const leather = new THREE.MeshPhysicalMaterial({ color: 0x4a3024, roughness: 0.55, clearcoat: 0.35, clearcoatRoughness: 0.4, sheen: 0.4, sheenColor: 0x8a5a44 });
  const stitch = new THREE.MeshStandardMaterial({ color: 0xc89b6a, roughness: 0.6 });
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x0d1117, roughness: 0.08, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.05 });
  const gold = new THREE.MeshStandardMaterial({ color: 0xd8b25c, metalness: 1, roughness: 0.22 });
  const white = new THREE.MeshPhysicalMaterial({ color: 0xf7f8f7, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.15 });
  const teal = new THREE.MeshPhysicalMaterial({ color: 0x2c8c7c, roughness: 0.3, clearcoat: 0.8 });
  const yellow = new THREE.MeshPhysicalMaterial({ color: 0xf2c230, roughness: 0.35, clearcoat: 0.6 });
  const ink = new THREE.MeshStandardMaterial({ color: 0x16233a, roughness: 0.5 });

  // ---------- objects ----------
  function wallet() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(1.9, 1.3, 0.32, 5, 0.12), leather));
    const flap = new THREE.Mesh(new RoundedBoxGeometry(1.92, 0.5, 0.06, 4, 0.03), leather);
    flap.position.set(0, 0.28, 0.17);
    g.add(flap);
    const line = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.02, 0.01), stitch);
    line.position.set(0, 0.05, 0.205);
    g.add(line);
    return g;
  }
  function phone() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(0.95, 1.95, 0.1, 6, 0.12), glass));
    const screenMat = new THREE.MeshBasicMaterial({ color: 0x1fb39a });
    const screen = new THREE.Mesh(new RoundedBoxGeometry(0.85, 1.8, 0.01, 4, 0.09), screenMat);
    screen.position.z = 0.051;
    g.add(screen);
    const card = new THREE.Mesh(new RoundedBoxGeometry(0.62, 0.32, 0.01, 3, 0.05), new THREE.MeshBasicMaterial({ color: 0xf2c230 }));
    card.position.set(0, 0.35, 0.058);
    g.add(card);
    return g;
  }
  function carKey() {
    const g = new THREE.Group();
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.07, 24, 64), gold);
    ring.position.x = -0.55;
    g.add(ring);
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.1, 24), gold);
    shaft.rotation.z = Math.PI / 2;
    shaft.position.x = 0.3;
    g.add(shaft);
    [0.45, 0.65].forEach((x) => {
      const tooth = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.18, 0.08), gold);
      tooth.position.set(x, -0.1, 0);
      g.add(tooth);
    });
    return g;
  }
  function idCard() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(1.7, 1.08, 0.04, 4, 0.08), white));
    const band = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.26, 0.045), teal);
    band.position.y = 0.38;
    g.add(band);
    const photo = new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.5, 0.05, 3, 0.04), ink);
    photo.position.set(-0.5, -0.12, 0.005);
    g.add(photo);
    [0.05, -0.12, -0.29].forEach((y, i) => {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(i === 0 ? 0.8 : 0.6, 0.07, 0.05), new THREE.MeshStandardMaterial({ color: 0xb8c4c0 }));
      bar.position.set(0.25 - (i === 0 ? 0 : 0.1), y, 0.005);
      g.add(bar);
    });
    return g;
  }
  function earbudsCase() {
    const g = new THREE.Group();
    g.add(new THREE.Mesh(new RoundedBoxGeometry(0.9, 0.72, 0.36, 8, 0.16), white));
    const seam = new THREE.Mesh(new THREE.BoxGeometry(0.88, 0.01, 0.37), new THREE.MeshStandardMaterial({ color: 0xc9d3cf }));
    seam.position.y = 0.12;
    g.add(seam);
    return g;
  }
  function claimTag() {
    const s = new THREE.Shape();
    const w = 1.5, h = 0.9, c = 0.22;
    s.moveTo(c, 0); s.lineTo(w, 0); s.lineTo(w, h); s.lineTo(c, h); s.lineTo(0, h - c); s.lineTo(0, c); s.lineTo(c, 0);
    const hole = new THREE.Path();
    hole.absarc(0.25, h / 2, 0.08, 0, Math.PI * 2, true);
    s.holes.push(hole);
    const geo = new THREE.ExtrudeGeometry(s, { depth: 0.05, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 3 });
    geo.center();
    return new THREE.Mesh(geo, yellow);
  }

  // ---------- layout (x, y, z, scale) ----------
  const items = [
    { obj: wallet(), pos: [0.6, 0.3, 0], s: 1.05 },
    { obj: phone(), pos: [2.6, 1.2, -0.8], s: 0.95 },
    { obj: carKey(), pos: [-1.4, -1.5, 1.0], s: 1.0 },
    { obj: idCard(), pos: [2.4, -1.4, 0.4], s: 0.9 },
    { obj: earbudsCase(), pos: [-1.6, 1.4, -0.6], s: 0.9 },
    { obj: claimTag(), pos: [0.4, -2.3, -1.2], s: 0.95 },
  ];
  items.forEach((it, i) => {
    it.obj.position.set(...it.pos);
    it.obj.scale.setScalar(it.s);
    it.obj.rotation.set(0.3 * Math.sin(i * 2.1), 0.6 * Math.cos(i * 1.3), 0.2 * Math.sin(i));
    it.base = it.obj.position.clone();
    it.speed = 0.5 + (i % 3) * 0.18;
    it.phase = i * 1.7;
    it.spin = new THREE.Vector3(0.15 + (i % 2) * 0.1, 0.25 + (i % 3) * 0.08, 0.05);
    world.add(it.obj);
  });

  // ---------- sizing ----------
  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.position.z = w / h < 0.9 ? 11.5 : 8.6;
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(host);
  resize();

  // ---------- mouse parallax ----------
  const target = { x: 0, y: 0 };
  window.addEventListener("pointermove", (e) => {
    target.x = (e.clientX / window.innerWidth) * 2 - 1;
    target.y = (e.clientY / window.innerHeight) * 2 - 1;
  }, { passive: true });

  // entrance: objects fly in from depth
  let intro = 0;

  const clock = new THREE.Clock();
  let visible = true;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(host);

  function frame() {
    requestAnimationFrame(frame);
    if (!visible) return;
    const dt = Math.min(clock.getDelta(), 0.05);
    const t = clock.elapsedTime;
    intro = Math.min(intro + dt / 1.6, 1);
    const ease = 1 - Math.pow(1 - intro, 4);

    items.forEach((it) => {
      const o = it.obj;
      if (!reduce) {
        o.position.x = it.base.x;
        o.position.y = it.base.y + Math.sin(t * it.speed + it.phase) * 0.18;
        o.position.z = it.base.z - (1 - ease) * 8;
        o.rotation.x += it.spin.x * dt * 0.4;
        o.rotation.y += it.spin.y * dt * 0.4;
      } else {
        o.position.copy(it.base);
      }
      o.scale.setScalar(it.s * (0.4 + 0.6 * ease));
    });

    world.rotation.y += ((target.x * 0.35) - world.rotation.y) * 0.05;
    world.rotation.x += ((target.y * 0.2) - world.rotation.x) * 0.05;
    renderer.render(scene, camera);
  }
  frame();
}
