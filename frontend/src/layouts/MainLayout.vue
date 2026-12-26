<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { getStoredUser, logout } from '../api/auth.js'
import UiIcon from '../components/UiIcon.vue'

const router = useRouter()
const username = getStoredUser()?.username || '游客'
const collapsed = ref(localStorage.getItem('cf.compactNav') === 'yes')
const navItems = [
  ['/', '工作台', 'home'], ['/route-planning', '路线规划', 'route'],
  ['/knowledge-graph', '知识图谱', 'graph'], ['/literature', '文献检索', 'book'],
  ['/experiment', '实验助手', 'flask'], ['/laboratory', '实验室管理', 'layers'],
]
function toggle() {
  collapsed.value = !collapsed.value
  localStorage.setItem('cf.compactNav', collapsed.value ? 'yes' : 'no')
}
async function handleLogout() {
  const failure = await router.push('/login')
  if (!failure) logout()
}
</script>
<template>
  <div class="app-shell" :class="{ compact: collapsed }">
    <a class="skip" href="#workspace">跳到工作区</a>
    <header class="rail">
      <RouterLink class="brand" to="/" aria-label="ChemFinder 首页"><img src="/favicon.svg" alt="" /><span>ChemFinder</span></RouterLink>
      <nav aria-label="研究工作区">
        <RouterLink v-for="[path, label, icon] in navItems" :key="path" :to="path" :aria-label="label" :title="label">
          <UiIcon :name="icon" :size="20" /><span>{{ label }}</span>
        </RouterLink>
      </nav>
      <button class="collapse" :aria-label="collapsed ? '展开侧栏' : '收起侧栏'" :title="collapsed ? '展开侧栏' : '收起侧栏'" @click="toggle">
        <UiIcon name="panel" /><span>收起侧栏</span>
      </button>
      <div class="account">
        <span class="avatar" aria-hidden="true">{{ username.slice(0, 1).toUpperCase() }}</span>
        <strong :title="username">{{ username }}</strong>
        <button @click="handleLogout" aria-label="退出" title="退出登录"><UiIcon name="exit" /></button>
      </div>
    </header>
    <main class="workspace" id="workspace" tabindex="-1"><slot /></main>
  </div>
</template>
<style scoped>
.app-shell { --rail:216px; display:grid; grid-template-columns:var(--rail) minmax(0,1fr); min-height:100svh }
.skip { position:fixed; top:-100px; left:10px; background:white; padding:10px; z-index:30 }
.skip:focus { top:10px }
.rail { position:sticky; top:0; height:100dvh; display:flex; flex-direction:column; gap:8px; padding:30px 16px 18px; background:white; border-right:1px solid var(--border); overflow:auto }
.brand { margin:0 5px 34px }
nav { display:grid; gap:7px }
nav a,.collapse,.account { display:flex; gap:13px; align-items:center; padding:0 15px; height:46px; border-radius:9px; font-size:15px; color:var(--text-light); font-weight:500 }
nav a:hover,.collapse:hover,.account button:hover { color:var(--primary); background:var(--bg) }
nav a.router-link-active { background:#eaf0ff; color:var(--primary); font-weight:650 }
button { cursor:pointer; border:none; background:none }
.collapse { margin-top:auto; flex-shrink:0; font-size:13px }
.account { border-top:1px solid var(--border); border-radius:0; padding:18px 6px 0; height:auto; gap:9px }
.account strong { min-width:0; font-size:14px; text-overflow:ellipsis; overflow:hidden; white-space:nowrap; color:var(--text) }
.account button,.avatar { flex:none; display:grid; place-items:center; width:34px; height:34px; border-radius:50% }
.avatar { color:#244ca5; background:#e1ebff; font-weight:650 }
.account button { margin-left:auto }
.workspace { min-width:0; width:min(100%,1380px); margin-inline:auto; padding:clamp(24px,2.7vw,42px) clamp(22px,3.1vw,54px) 60px; outline:none !important }
@media(min-width:1101px){
  .compact { --rail:80px }
  .compact :is(.brand span,nav span,.collapse span,.avatar,.account strong) { display:none }
  .compact :is(.brand,nav a,.collapse,.account) { justify-content:center; padding-inline:0; margin-inline:0 }
  .compact .account button { margin:0 }
}
@media(min-width:821px) and (max-width:1100px){
  .app-shell { --rail:84px }
  .rail { padding-inline:8px }
  .brand { justify-content:center; margin-bottom:19px }
  .brand span,.collapse,.avatar,.account strong { display:none }
  nav a { flex-direction:column; justify-content:center; height:68px; padding:0; gap:4px; font-size:12px }
  .account { margin-top:auto; justify-content:center }
  .account button { margin:0 }
}
@media(max-width:820px){
  .app-shell { display:block }
  .rail { position:static; padding:12px 4% 0; height:auto; border:0; border-bottom:1px solid var(--border); flex-direction:row; flex-wrap:wrap; align-items:center; gap:9px; overflow:visible }
  .brand { margin:0; font-size:20px }
  .brand img,.avatar { width:30px; height:30px }
  .account { margin-left:auto; padding:0; border:0; gap:6px }
  .account strong { max-width:7ch }
  .collapse { display:none }
  nav { order:3; width:100%; display:flex; justify-content:space-between; gap:2px }
  nav a { gap:6px; font-size:13px; height:41px; padding:0 4px; border-radius:0; border-bottom:2px solid transparent }
  nav a.router-link-active { background:none; border-color:var(--primary) }
  .workspace { padding:21px 4% 42px }
}
@media(max-width:580px) { nav svg,.account strong { display:none } }
@media(max-width:440px) { nav { display:grid; grid-template-columns:repeat(3,1fr) } nav a { font-size:13px; justify-content:center; height:34px } }
</style>
