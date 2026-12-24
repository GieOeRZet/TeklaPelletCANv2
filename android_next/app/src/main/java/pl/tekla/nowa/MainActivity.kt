package pl.tekla.nowa

import android.os.Bundle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

class MainActivity : androidx.fragment.app.FragmentActivity() {
    @Deprecated("FragmentActivity") override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults); PermResult.cb?.let { PermResult.cb = null; it() }
    }
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState); enableEdgeToEdge()
        CrashLog.install(this); Ctl.init(this)
        setContent { Root(); AppTheme(Ctl.theme) { CrashNotice() } }
    }
    override fun onResume() { super.onResume(); if (!AppLock.isSet()) Ctl.unlocked = true }
    override fun onStop() { BoilerAccess.lock(); if (!isChangingConfigurations) Ctl.unlocked = false; super.onStop() }
}
