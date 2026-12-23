<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import UiIcon from '../components/UiIcon.vue'
import ReactionScheme from '../components/ReactionScheme.vue'
import { login, register } from '../api/auth.js'

const router = useRouter()
const route = useRoute()
const mode = ref('login') // login | register
const username = ref('')
const password = ref('')
const loading = ref(false)
const errorMsg = ref('')

function fillDemo() {
  switchMode('login')
  username.value = 'demo'
  password.value = 'demo123'
}

function switchMode(m) {
  mode.value = m
  errorMsg.value = ''
}

async function submit() {
  if (!username.value.trim() || !password.value) {
    errorMsg.value = '请输入用户名和密码'
    return
  }
  loading.value = true
  errorMsg.value = ''
  try {
    if (mode.value === 'login') {
      await login(username.value.trim(), password.value)
    } else {
      await register(username.value.trim(), password.value)
    }
    // Preserve internal deep links (including the multi-step example) after login.
    const redirect = route.query.redirect
    const dest = typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
      ? router.resolve(redirect) : null
    router.replace(dest?.name && dest.name !== 'Login'
      ? { name: dest.name, query: dest.query, hash: dest.hash }
      : { name: 'Dashboard' })
  } catch (e) {
    errorMsg.value = e.response?.data?.message || '操作失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="login-root">
    <section class="folio">
      <div class="brand"><img src="/favicon.svg" alt="" />ChemFinder</div>
      <div class="folio-body">
        <h1>化学合成路线<br />分析工作台</h1>
        <ReactionScheme />
      </div>
      <span class="school">兰州交通大学</span>
    </section>
    <section class="login-form">
      <h2>{{ mode === 'login' ? '登录工作台' : '创建账号' }}</h2>
      <div class="lc-tabs"><button v-for="[value,label] in [['login','登录'],['register','注册']]" :key="value" :aria-pressed="mode === value" type="button" @click="switchMode(value)">{{ label }}</button></div>
      <form @submit.prevent="submit">
        <label>用户名<input v-model="username" placeholder="用户名" autocomplete="username" required /></label>
        <label>密码<input v-model="password" type="password" placeholder="密码（至少 4 位）" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" required /></label>
        <p v-if="errorMsg" role="alert" class="lc-error">{{ errorMsg }}</p>
        <button class="submit" type="submit" :disabled="loading">{{ loading ? '请稍候…' : (mode === 'login' ? '登录' : '注册') }}</button>
      </form>
      <div class="lc-hint" v-if="mode === 'login'">
        <div>演示账号 <b>demo</b>　密码 <b>demo123</b></div>
        <button :disabled="loading" @click="fillDemo">填入账号 <UiIcon name="arrow" :size="15" /></button>
      </div>
    </section>
  </main>
</template>
<style scoped>
.login-root { min-height:100svh; display:grid; grid-template-columns:minmax(0,1.05fr) minmax(0,1fr); background:#fff }
.folio { background:#142c6c radial-gradient(#2a4484 .9px,transparent 1px) 0 0/23px 23px; color:white; display:flex; flex-direction:column; justify-content:space-between; gap:42px; padding:clamp(35px,5vw,86px) }
.brand { color:white; font-size:26px; letter-spacing:-1px }
.brand img { width:40px; height:40px }
.folio h1 { font-size:clamp(34px,4.1vw,68px); line-height:1.24; letter-spacing:-.045em; margin-bottom:clamp(40px,6vh,88px); font-weight:650 }
.folio .scheme { max-width:590px; padding:24px 0 28px; border-block:1px solid #4161a9 }
.folio :deep(.formula) { max-width:225px }
.school { color:#d4e4ff; font-size:15px; font-weight:550 }
.login-form { align-self:center; justify-self:center; width:min(78%,390px); padding:42px 0 }
.login-form h2 { font-size:31px; font-weight:650; letter-spacing:-.03em; margin-bottom:22px }
.lc-tabs { display:flex; gap:31px; border-bottom:1px solid var(--border); margin-bottom:26px }
button { cursor:pointer; border:0; background:none }
.lc-tabs button { color:var(--text-light); font-weight:500; font-size:15px; padding:8px 7px 11px; margin-bottom:-1px; border-bottom:3px solid transparent }
.lc-tabs button[aria-pressed=true] { color:var(--primary); border-color:var(--primary); font-weight:650 }
form,label { display:grid; gap:7px; font-weight:550 }
form { gap:21px }
input { border:1px solid #ced9e9; border-radius:8px; padding:13px 14px; font-size:15px; background:white; width:100% }
.submit { color:white; background:var(--primary); border-radius:8px; min-height:47px; font-weight:650; font-size:16px; margin-top:4px }
.submit:hover { background:#273fae }
.submit:disabled { opacity:.6 }
.lc-hint { display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; color:var(--text-light); font-size:13px; margin-top:20px; background:#f3f6ff; padding:12px 15px; border-radius:8px }
.lc-hint b { color:#263859; font-weight:600 }
.lc-hint button { color:var(--primary); font-weight:600; padding:4px 0 }
.lc-error { color:var(--danger); font-size:13px }
@media(max-width:720px){
 .login-root { grid-template-columns:1fr; align-content:start }
 .folio { padding:19px 6% 24px; gap:16px }
 .brand { font-size:21px }
 .brand img { width:31px; height:31px }
 .folio-body { display:flex; align-items:center; gap:15px }
 .folio h1 { flex:none; font-size:clamp(19px,5vw,25px); margin:0 }
 .folio .scheme { border:0; padding:0; max-width:300px; margin-left:auto }
 .folio :deep(.chain) { --link:27px; padding:0 }
 .folio :deep(strong) { font-size:11px }
 .school { display:none }
 .login-form { width:min(87%,400px); padding:29px 0 }
 .login-form h2 { font-size:25px; margin-bottom:11px }
}
</style>
