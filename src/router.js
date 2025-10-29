import { createRouter, createWebHistory } from 'vue-router'

// 懒加载路由组件
const TimeLine = () => import('./views/TimeLine.vue')
const Album = () => import('./views/Album.vue')
const Map = () => import('./views/Map.vue')
const Tasks = () => import('./views/Tasks.vue')
const FileDetail = () => import('./views/FileDetail.vue')

const routes = [
  {
    path: '/',
    redirect: '/timeline'
  },
  {
    path: '/timeline',
    name: 'TimeLine',
    component: TimeLine,
    meta: {
      title: '时间轴'
    }
  },
  {
    path: '/album',
    name: 'Album',
    component: Album,
    meta: {
      title: '相册'
    }
  },
  {
    path: '/map',
    name: 'Map',
    component: Map,
    meta: {
      title: '地图'
    }
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: Tasks,
    meta: {
      title: '任务管理'
    }
  },
  {
    path: '/file/:id',
    name: 'FileDetail',
    component: FileDetail,
    meta: {
      title: '文件详情'
    }
  }
]

// 动态设置base路径，确保在开发环境和生产环境中都能正常工作
const basePath = process.env.NODE_ENV === 'production' ? '/app/' : '/';

const router = createRouter({
  history: createWebHistory(basePath),
  routes
})

// 路由前置守卫，设置页面标题
router.beforeEach((to, from, next) => {
  if (to.meta.title) {
    document.title = `${to.meta.title} - GeoGallery`
  }
  next()
})

export default router