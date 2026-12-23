<script setup>
import { computed } from 'vue'
import MarkdownIt from 'markdown-it'

const props = defineProps({ text: { type: String, required: true } })
const markdown = new MarkdownIt({ html: false, linkify: true, breaks: true }).disable('image')
const rendered = computed(() => markdown.render(props.text))
</script>

<template>
  <div class="markdown-body" v-html="rendered"></div>
</template>

<style scoped>
.markdown-body { overflow-wrap:anywhere; overflow-x:auto; line-height:1.8 }
.markdown-body :deep(h1), .markdown-body :deep(h2), .markdown-body :deep(h3), .markdown-body :deep(h4) { margin: 14px 0 8px; color: var(--primary); font-weight: 700; line-height: 1.4; }
.markdown-body :deep(h3) { font-size: 15px; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
.markdown-body :deep(h4) { font-size: 13px; }
.markdown-body :deep(p) { margin: 6px 0; }
.markdown-body :deep(ul), .markdown-body :deep(ol) { padding-left: 22px; margin: 6px 0; }
.markdown-body :deep(li) { margin: 3px 0; }
.markdown-body :deep(strong) { font-weight: 700; color: #111827; }
.markdown-body :deep(table) { width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 13px; }
.markdown-body :deep(th), .markdown-body :deep(td) { border: 1px solid var(--border); padding: 6px 10px; text-align: left; }
.markdown-body :deep(th) { background: #F3F4F6; }
.markdown-body :deep(code) { font-family: var(--mono); background: #F3F4F6; padding: 1px 5px; border-radius: 4px; font-size: 12px; }
.markdown-body :deep(pre) { background: #1F2937; color: #F9FAFB; padding: 12px; border-radius: 8px; overflow-x: auto; margin: 8px 0; }
.markdown-body :deep(pre code) { background: none; color: inherit; padding: 0; }
.markdown-body :deep(blockquote) { border-left: 3px solid var(--primary-light); padding-left: 12px; color: var(--text-light); margin: 8px 0; }
</style>
