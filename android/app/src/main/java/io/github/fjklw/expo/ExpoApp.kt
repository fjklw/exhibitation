package io.github.fjklw.expo

import android.app.Application
import android.content.Context
import io.github.fjklw.expo.data.EventRepository
import io.github.fjklw.expo.data.PrefsStore
import io.github.fjklw.expo.work.DailyCheckWorker
import io.github.fjklw.expo.work.Notifier

/** 앱 전체에서 하나씩만 쓰는 객체들 */
class AppContainer(context: Context) {
    val events = EventRepository(context.filesDir)
    val prefs = PrefsStore(context)
}

class ExpoApp : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
        Notifier.createChannels(this)
        DailyCheckWorker.schedule(this)
    }
}
