import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

// 路由配置：登录/注册是公开页，其余需要登录；/admin 需要管理员权限
const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/Register.vue'),
    meta: { public: true, title: '注册' }
  },
  {
    path: '/',
    component: () => import('@/layouts/ChatLayout.vue'),
    meta: { requiresAuth: true },
    children: [
      {
        path: '',
        name: 'chat',
        component: () => import('@/views/chat/ChatHome.vue'),
        meta: { title: '智能问答' }
      }
    ]
  },
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, requiresAdmin: true },
    children: [
      {
        path: '',
        name: 'admin',
        component: () => import('@/views/admin/KnowledgeManage.vue'),
        meta: { title: '知识库管理' }
      }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫：进入每个页面之前检查登录状态和权限
router.beforeEach((to, from, next) => {
  const userStore = useUserStore()

  if (to.meta.public) {
    // 已登录用户访问登录/注册页 → 直接跳回首页
    if (userStore.token && (to.path === '/login' || to.path === '/register')) {
      return next(userStore.isAdmin ? '/admin' : '/')
    }
    return next()
  }

  if (!userStore.token) {
    // 未登录 → 跳登录页，记录来源，登录后跳回
    return next({ path: '/login', query: { redirect: to.fullPath } })
  }

  // 需要管理员权限但用户不是管理员 → 跳回问答首页
  if (to.meta.requiresAdmin && !userStore.isAdmin) {
    return next('/')
  }

  next()
})

// 设置页面标题
router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} - 电商知识库问答` : '电商知识库问答'
})

export default router
