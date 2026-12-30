// dev / build / preview 的统一入口（见 package.json scripts）。
// Vite 8 的打包器 rolldown 默认按 CPU 核数开线程；在可用提交内存紧张的机器上会报
// "memory allocation failed" 而失败。这里在加载 vite 之前把线程数限制为 1（必须先于加载设置才生效）。
// 如需恢复多线程，运行前自行设置环境变量 RAYON_NUM_THREADS 即可。
process.env.RAYON_NUM_THREADS ??= '1'

await import('../node_modules/vite/bin/vite.js')
