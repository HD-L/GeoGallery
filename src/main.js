import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import 'leaflet/dist/leaflet.css'

const app = createApp(App)

// 完全禁用Element Plus的roving-focus功能，解决版本兼容性问题
// 添加全面的配置以确保生产环境正常运行
app.use(ElementPlus, {
  rovingFocus: false,
  // 添加额外的兼容性配置
  zIndex: 3000,
  // 禁用性能优化相关的可能导致问题的功能
  size: 'default',
  // 确保组件的默认行为更稳定
  experimentalFeatures: {
    // 禁用可能导致问题的实验性功能
    newComponent: false
  }
})

app.use(router)

// 挂载应用前添加错误捕获
app.config.errorHandler = (err, vm, info) => {
  console.error('Vue应用错误:', err)
  console.info('错误信息:', info)
}

app.mount('#app')