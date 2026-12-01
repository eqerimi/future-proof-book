import yaml from "js-yaml";

export function renderPortableWidgets(markdown: string): string {
  return markdown.replace(
    /```widget:([a-zA-Z0-9_-]+)\n([\s\S]*?)```/g,
    (_, widgetName: string, rawConfig: string) => {
      const config = (yaml.load(rawConfig) as Record<string, number>) || {};
      if (widgetName === "compound-calculator") {
        const principal = config.principal ?? 10000;
        const rate = (config.rate ?? 0.07) * 100;
        const years = config.years ?? 20;
        return [
          '<div class="book-widget" data-widget="compound-calculator">',
          '  <div class="widget-header">Interactive Model: Compound Growth</div>',
          '  <div class="widget-grid">',
          `    <label>Principal ($) <input type="number" class="w-principal" value="${principal}" min="0" step="500" /></label>`,
          `    <label>Annual Rate (%) <input type="number" class="w-rate" value="${rate.toFixed(1)}" min="0" max="50" step="0.5" /></label>`,
          `    <label>Years <input type="number" class="w-years" value="${years}" min="1" max="60" /></label>`,
          "  </div>",
          '  <div class="widget-output">Projected Value: <strong class="w-result">$0</strong></div>',
          "</div>"
        ].join("\n");
      }
      return `<blockquote><strong>[Interactive Widget: ${widgetName}]</strong></blockquote>`;
    }
  );
}
