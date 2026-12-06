import type { MarkdownIt, Token } from "markdown-it";

type CoreRule = Parameters<MarkdownIt["core"]["ruler"]["push"]>[1];

const nextId = Symbol("task-list:id");

function setAttr(token: Token, name: string, value: string): void {
  const index = token.attrIndex(name);
  if (index < 0) token.attrPush([name, value]);
  else token.attrs![index] = [name, value];
}

// "[ ] ", "[x] " or "[X] " at the start of an item, with a plain or a no-break space.
function taskMark(content: string): boolean | "checked" {
  if (content.length < 4 || content.charCodeAt(0) !== 91 || content.charCodeAt(2) !== 93) return false;
  const after = content.charCodeAt(3);
  if (after !== 32 && after !== 160) return false;
  const mark = content.charCodeAt(1);
  return mark === 120 || mark === 88 ? "checked" : mark === 32 || mark === 160;
}

/**
 * The task list rule of @mdit/plugin-tasklist 1.1.4 with `disabled: true, label: false`, token for
 * token. That plugin finds the list of each task by walking back over every earlier token of the
 * list, so one long task list cost the square of its length. Here the last token seen at each
 * level is kept while going forward, which names the same token.
 */
export const taskListRule: CoreRule = (state) => {
  const tokens = state.tokens;
  const env = state.env as { [nextId]: number };
  env[nextId] ??= 0;
  const lastAtLevel: number[] = [];
  for (let index = 0; index < tokens.length; index++) {
    const token = tokens[index]!;
    if (index >= 2 && token.type === "inline" && tokens[index - 1]!.type === "paragraph_open" && tokens[index - 2]!.type === "list_item_open") {
      const mark = taskMark(token.content);
      if (mark !== false) {
        token.children ??= [];
        token.children[0]!.content = token.children[0]!.content.slice(3);
        const checkbox = new state.Token("checkbox_input", "input", 0);
        checkbox.attrs = [["type", "checkbox"], ["class", "task-list-item-checkbox"], ["id", `task-item-${env[nextId]++}`]];
        if (mark === "checked") checkbox.attrs.push(["checked", "checked"]);
        checkbox.attrs.push(["disabled", "disabled"]);
        token.children.unshift(checkbox);
        const item = tokens[index - 2]!;
        setAttr(item, "class", "task-list-item");
        // The nearest earlier token one level up is the list that holds the item.
        setAttr(tokens[lastAtLevel[item.level - 1] ?? -1]!, "class", "task-list-container");
      }
    }
    lastAtLevel[token.level] = index;
  }
};

export function taskList(md: MarkdownIt): void {
  md.core.ruler.after("inline", "task_list", taskListRule);
}
