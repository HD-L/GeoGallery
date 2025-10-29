<template>
  <div class="app-container">
    <el-container class="main-container">
      <!-- 侧边栏导航 -->
      <el-aside width="240px" class="sidebar">
        <div class="logo">
          <h1>GeoGallery</h1>
        </div>
        <el-menu
          :default-active="activeMenu"
          class="menu"
          router
          background-color="#001529"
          text-color="#fff"
          active-text-color="#409EFF"
        >
          <el-menu-item index="/timeline">
            <el-icon><Calendar /></el-icon>
            <span>时间轴</span>
          </el-menu-item>
          <el-menu-item index="/album">
            <el-icon><Folder /></el-icon>
            <span>相册</span>
          </el-menu-item>
          <el-menu-item index="/map">
            <el-icon><Location /></el-icon>
            <span>地图</span>
          </el-menu-item>
          <el-menu-item index="/tasks">
            <el-icon><Operation /></el-icon>
            <span>任务管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>
      
      <!-- 主内容区域 -->
      <el-container>
        <!-- 顶部栏 -->
        <el-header class="header">
          <div class="header-title">{{ pageTitle }}</div>
          <div class="header-actions">
            <el-button type="primary" @click="refreshData">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </el-header>
        
        <!-- 路由视图 -->
        <el-main class="content">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <keep-alive :include="keepAliveComponents">
                <component :is="Component" />
              </keep-alive>
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Calendar, Folder, Location, Operation, Refresh } from '@element-plus/icons-vue'

export default {
  name: 'App',
  components: {
    Calendar,
    Folder,
    Location,
    Operation,
    Refresh
  },
  setup() {
    const route = useRoute()
    const router = useRouter()
    
    // 需要缓存的组件名
    const keepAliveComponents = ['TimeLine', 'Album', 'Map']
    
    // 当前激活的菜单项
    const activeMenu = computed(() => {
      return route.path
    })
    
    // 页面标题
    const pageTitle = computed(() => {
      return route.meta.title || 'GeoGallery'
    })
    
    // 刷新数据
    const refreshData = () => {
      // 触发当前页面的数据刷新
      window.dispatchEvent(new CustomEvent('refresh-data'))
    }
    
    // 监听路由变化
    watch(() => route.path, (newPath) => {
      console.log('路由变化:', newPath)
    })
    
    onMounted(() => {
      console.log('App mounted')
    })
    
    return {
      activeMenu,
      pageTitle,
      keepAliveComponents,
      refreshData
    }
  }
}
</script>

<style>
/* 全局样式重置 */
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  color: #333;
}

/* 应用容器 */
.app-container {
  height: 100vh;
  overflow: hidden;
}

.main-container {
  height: 100%;
}

/* 侧边栏样式 */
.sidebar {
  background-color: #001529;
  padding-top: 0;
}

.logo {
  height: 64px;
  background-color: #002140;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 18px;
  font-weight: bold;
}

.menu {
  border-right: none;
  height: calc(100% - 64px);
}

/* 顶部栏样式 */
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.header-title {
  font-size: 18px;
  font-weight: 500;
  color: #303133;
}

.header-actions {
  display: flex;
  gap: 10px;
}

/* 内容区域样式 */
.content {
  padding: 20px;
  overflow-y: auto;
  background-color: #f5f7fa;
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

/* 响应式设计 */
@media screen and (max-width: 768px) {
  .sidebar {
    display: none;
  }
  
  .header {
    padding: 0 10px;
  }
  
  .content {
    padding: 10px;
  }
}
</style>