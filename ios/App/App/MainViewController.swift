import UIKit
import Capacitor

/// Webbvyn för spelet. Registrerar appens egna Capacitor-plugin, här köpet i appen (KlampStorePlugin).
/// Main.storyboard pekar på den här klassen i stället för CAPBridgeViewController.
class MainViewController: CAPBridgeViewController {
    override open func capacitorDidLoad() {
        bridge?.registerPluginInstance(KlampStorePlugin())
    }
}
