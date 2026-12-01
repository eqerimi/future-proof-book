import fs from "node:fs";
import path from "node:path";
import yaml from "js-yaml";
import { marked } from "marked";
import { renderPortableWidgets } from "./widgetParser";

export interface BookPassage {
  chapterSlug: string;
  chapterTitle: string;
  sectionTitle: string;
  anchor: string;
  excerpt: string;
}

export interface ChapterData {
  slug: string;
  title: string;
  fileName: string;
  html: string;
  passages: BookPassage[];
}

function slugifyHeading(text: string): string {
  return text.toLowerCase().replace(/[^a-z0-9\s-]/g, "").trim().replace(/\s+/g, "-");
}

marked.use({
  renderer: {
    heading({ text, depth }) {
      return `<h${depth} id="${slugifyHeading(text)}">${text}</h${depth}>\n`;
    },
  },
});

function extractPassages(chapterSlug: string, chapterTitle: string, markdown: string): BookPassage[] {
  const passages: BookPassage[] = [];
  const cleanMd = markdown.replace(/```[\s\S]*?```/g, "");
  let currentSection = chapterTitle;
  let currentAnchor = "";
  let buffer: string[] = [];

  const flush = () => {
    const text = buffer.join(" ").replace(/[#>*`_]/g, "").trim();
    if (text.length >= 30) {
      passages.push({ chapterSlug, chapterTitle, sectionTitle: currentSection, anchor: currentAnchor, excerpt: text });
    }
    buffer = [];
  };

  for (const line of cleanMd.split("\n")) {
    const h = line.match(/^#{1,3}\s+(.+)$/);
    if (h) {
      flush();
      currentSection = h[1].trim();
      currentAnchor = slugifyHeading(currentSection);
    } else if (line.trim() === "") {
      flush();
    } else {
      buffer.push(line.trim());
    }
  }
  flush();
  return passages;
}

const CONTENT_DIR = path.resolve("src/content");

export function loadBook() {
  const meta = yaml.load(fs.readFileSync(path.join(CONTENT_DIR, "book.yaml"), "utf-8")) as Record<string, any>;
  const chapters: ChapterData[] = (meta.chapters || []).map((relPath: string) => {
    const fileName = path.basename(relPath);
    const slug = fileName.replace(/\.md$/i, "");
    const markdown = fs.readFileSync(path.join(CONTENT_DIR, "chapters", fileName), "utf-8");
    const headingMatch = markdown.match(/^#\s+(.+)$/m);
    const title = headingMatch ? headingMatch[1].trim() : slug;
    const html = marked.parse(renderPortableWidgets(markdown)) as string;
    return { slug, title, fileName, html, passages: extractPassages(slug, title, markdown) };
  });

  const slug = (meta.title || "living-book").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  const version = meta.version || "0.1.0";

  return {
    title: meta.title || "Living Book",
    subtitle: meta.subtitle || "",
    author: meta.author || "Author",
    version,
    license: meta.license || "CC-BY-SA-4.0",
    downloads: meta.downloads || { pdf: `/downloads/${slug}-v${version}.pdf`, epub: `/downloads/${slug}-v${version}.epub` },
    chapters,
  };
}
