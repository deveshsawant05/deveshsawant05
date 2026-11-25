const rootUrl = new URL("../", import.meta.url);
const params = new URLSearchParams(location.search);
const systemDark = matchMedia("(prefers-color-scheme: dark)");
const systemReducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const smallScreen = matchMedia("(max-width: 600px)");
const nativePictures = params.get("native") === "1";
const validWidths = new Set(["auto", "desktop", "mobile", "content"]);

const options = {
  theme: params.get("theme") === "dark" || (!params.has("theme") && systemDark.matches) ? "dark" : "light",
  width: validWidths.has(params.get("width")) ? params.get("width") : "auto",
  motion: params.has("motion") ? params.get("motion") !== "off" : !systemReducedMotion.matches,
};

const page = document.documentElement;
const readme = document.querySelector("#readme");
const isolated = document.querySelector("#isolated");
const select = document.querySelector("#components");
const status = document.querySelector("#preview-status");
const motion = document.querySelector("input[name=motion]");
let components = [];
let readmePictures = [];
let isolatedPictures = [];

page.dataset.clean = String(params.get("clean") === "1");

function initControls() {
  for (const input of document.querySelectorAll("input[name=theme], input[name=width]")) {
    input.checked = options[input.name] === input.value;
    input.addEventListener("change", () => {
      if (!input.checked) return;
      options[input.name] = input.value;
      updateParam(input.name, input.value);
      render();
    });
  }
  motion.checked = options.motion;
  motion.addEventListener("change", () => {
    options.motion = motion.checked;
    updateParam("motion", motion.checked ? "on" : "off");
    render();
  });
  smallScreen.addEventListener("change", render);
  select.addEventListener("change", inspect);
}

function updateParam(name, value) {
  const url = new URL(location.href);
  url.searchParams.set(name, value);
  history.replaceState(null, "", url);
}

function mediaMatches(media) {
  return media.split(/\s+and\s+/i).every((condition) => {
    const color = /\(\s*prefers-color-scheme:\s*(dark|light)\s*\)/i.exec(condition);
    if (color) return options.theme === color[1].toLowerCase();
    const width = /\(\s*(max|min)-width:\s*(\d+)px\s*\)/i.exec(condition);
    if (!width) return matchMedia(condition).matches;

    let viewport = window.innerWidth;
    if (options.width === "mobile") viewport = Math.min(viewport, 430);
    if (options.width === "desktop" || options.width === "content") viewport = Math.max(viewport, 846);
    return width[1] === "max" ? viewport <= Number(width[2]) : viewport >= Number(width[2]);
  });
}

function imageUrl(value) {
  const url = new URL(value, rootUrl);
  if (!options.motion && url.origin === rootUrl.origin && url.pathname.endsWith(".svg")) {
    url.searchParams.set("preview-motion", "off");
    url.hash = "still";
  }
  return url.href;
}

function setAttribute(element, name, value) {
  if (element.getAttribute(name) !== value) element.setAttribute(name, value);
}

function picturesIn(container) {
  return [...container.querySelectorAll("img[src]")].map((img) => ({
    img,
    fallback: img.getAttribute("src"),
    sources: [...(img.closest("picture")?.querySelectorAll("source[srcset]") || [])].map((source) => ({
      element: source,
      media: source.getAttribute("media") || "all",
      url: source.getAttribute("srcset"),
    })),
  }));
}

function paint(pictures) {
  for (const {img, fallback, sources} of pictures) {
    if (nativePictures) {
      for (const source of sources) setAttribute(source.element, "srcset", imageUrl(source.url));
      setAttribute(img, "src", imageUrl(fallback));
    } else {
      const match = sources.find((source) => mediaMatches(source.media));
      for (const source of sources) setAttribute(source.element, "media", "not all");
      setAttribute(img, "src", imageUrl(match?.url || fallback));
    }
  }
}

function render() {
  page.dataset.theme = options.theme;
  page.dataset.width = options.width;
  paint(readmePictures);
  paint(isolatedPictures);
}

function inspect() {
  const component = select.value === "all" ? null : components[Number(select.value)];
  readme.hidden = Boolean(component);
  isolated.hidden = !component;
  const fragment = document.createElement("template").content;
  if (component) fragment.append(component.cloneNode(true));
  isolatedPictures = picturesIn(fragment);
  paint(isolatedPictures);
  isolated.replaceChildren(fragment);
}

function installReadme(html) {
  const template = document.createElement("template");
  template.innerHTML = html;
  for (const anchor of template.content.querySelectorAll("a[href]")) {
    anchor.href = new URL(anchor.getAttribute("href"), rootUrl).href;
  }

  components = [...template.content.querySelectorAll("img[src]")].map((img, index) => {
    const alt = img.alt.trim() || "Image";
    const concise = alt.length > 58 ? alt.slice(0, 55).replace(/\s+\S*$/, "") + "…" : alt;
    select.add(new Option(concise, String(index)));

    const image = img.closest("picture") || img;
    const link = img.closest("a");
    if (!link) return image.cloneNode(true);

    const clone = link.cloneNode(false);
    clone.append(image.cloneNode(true));
    return clone;
  });
  readmePictures = picturesIn(template.content);
  paint(readmePictures);
  readme.append(template.content);
  select.disabled = components.length === 0;
}

function setProfile(profile) {
  const setText = (selector, content) => {
    document.querySelector(selector).textContent = content;
  };
  const setHref = (selector, url) => {
    document.querySelector(selector).href = url;
  };
  document.title = profile.name + " · GitHub profile preview";
  setText("#avatar", profile.name.split(/\s+/).map((name) => name[0]).slice(0, 2).join(""));
  setText("#github-crumb", profile.username);
  setText("#repo-owner", profile.username);
  setText("#profile-name", profile.name);
  setText("#profile-handle", profile.username);
  setText("#profile-site", profile.website.label);
  setHref("#github-crumb", profile.github);
  setHref("#profile-site", profile.website.url);
  setHref("#overview-link", profile.github);
  setHref("#repositories-link", new URL("?tab=repositories", profile.github));
  setHref("#stars-link", new URL("?tab=stars", profile.github));
}

async function load(path, as) {
  const response = await fetch(new URL(path, rootUrl), {cache: "no-cache"});
  if (!response.ok) throw new Error(path + " returned HTTP " + response.status);
  return response[as]();
}

initControls();
render();

try {
  const [profile, html] = await Promise.all([load("profile.json", "json"), load("README.md", "text")]);
  setProfile(profile);
  installReadme(html);
  if (readmePictures.length === 0) throw new Error("README.md contains no generated image markup");
  render();
  status.hidden = true;
  await Promise.allSettled(readmePictures.map(({img}) => img.decode()));
  page.dataset.ready = "true";
} catch (error) {
  status.textContent = "The preview could not load. Build the README, then serve this directory through an HTTP server.";
  page.dataset.ready = "error";
  console.error(error);
}
