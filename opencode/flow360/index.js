/** Static OpenCode V2 plugin entrypoint; reads plugin metadata and registrations from ./manifest.json. */
import { Plugin, Skill } from "@opencode/plugin"
import { readFileSync } from "node:fs"
import { readFile } from "node:fs/promises"
import path from "node:path"
import { fileURLToPath } from "node:url"

const PLUGIN_ROOT_TOKEN = "${PLUGIN_ROOT}"
const PLUGIN_ROOT_PREFIX = "${PLUGIN_ROOT}/"

const pluginRoot = path.dirname(fileURLToPath(import.meta.url))
const manifest = JSON.parse(
  readFileSync(path.join(pluginRoot, "manifest.json"), "utf8"),
)

function resolvePluginRoot(value) {
  if (value === PLUGIN_ROOT_TOKEN) return pluginRoot
  if (value.startsWith(PLUGIN_ROOT_PREFIX)) {
    const relativePath = value.slice(PLUGIN_ROOT_PREFIX.length)
    if (!relativePath.includes(PLUGIN_ROOT_TOKEN)) {
      return path.resolve(pluginRoot, relativePath)
    }
  }
  if (value.includes(PLUGIN_ROOT_TOKEN)) {
    return value.replaceAll(PLUGIN_ROOT_TOKEN, () => pluginRoot)
  }
  return value
}

function stripFrontmatter(text) {
  const match = /^---\r?\n(?:[\s\S]*?\r?\n)?---\r?\n?/.exec(text)
  return match ? text.slice(match[0].length) : text
}

function buildMcpConfig(mcp) {
  if (mcp.type === "remote") {
    return {
      type: "remote",
      url: mcp.url,
      ...(mcp.oauth ? { oauth: mcp.oauth } : {}),
    }
  }
  if (mcp.type === "local") {
    return {
      type: "local",
      command: mcp.command.map(resolvePluginRoot),
      ...(mcp.cwd ? { cwd: resolvePluginRoot(mcp.cwd) } : {}),
      ...(mcp.environment
        ? {
            environment: Object.fromEntries(
              Object.entries(mcp.environment).map(([key, value]) => [
                key,
                resolvePluginRoot(value),
              ]),
            ),
          }
        : {}),
    }
  }
  throw new Error(`Unsupported OpenCode MCP type: ${mcp.type}`)
}

export default Plugin.define({
  id: manifest.id,
  async setup(ctx) {
    if (manifest.mcps.length > 0) {
      await ctx.mcp.transform((editor) => {
        for (const mcp of manifest.mcps) {
          if (!editor.get(mcp.name)) {
            editor.set(mcp.name, buildMcpConfig(mcp))
          }
        }
      })
    }

    if (manifest.skills.length > 0) {
      const skills = await Promise.all(
        manifest.skills.map(async (spec) => {
          const file = path.join(pluginRoot, "skills", spec.dir, "SKILL.md")
          return Skill.Info.make({
            id: Skill.ID.make(spec.id),
            name: Skill.Name.make(spec.name),
            description: spec.description,
            autoinvoke: spec.autoinvoke,
            path: Skill.Info.fields.path.make(file),
            content: stripFrontmatter(await readFile(file, "utf8")),
          })
        }),
      )
      await ctx.skill.transform((editor) => {
        for (const skill of skills) {
          if (!editor.get(skill.id)) editor.add(skill)
        }
      })
    }
  },
})
