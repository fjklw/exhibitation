package io.github.fjklw.expo

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import io.github.fjklw.expo.ui.AppViewModel
import io.github.fjklw.expo.ui.ExpoScreen
import io.github.fjklw.expo.ui.theme.ExpoTheme
import io.github.fjklw.expo.work.Notifier

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    private val notifPermission = registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        if (savedInstanceState == null) vm.openFrom(intent?.getStringExtra(Notifier.EXTRA_OPEN))
        setContent {
            ExpoTheme {
                ExpoScreen(vm, requestNotifPermission = {
                    if (Build.VERSION.SDK_INT >= 33) notifPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
                })
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        vm.openFrom(intent.getStringExtra(Notifier.EXTRA_OPEN))
    }
}
