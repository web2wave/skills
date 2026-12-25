import SwiftUI

struct PaywallView: View {
    @State private var freeTrialToggle = true
    var body: some View {
        VStack {
            Text("Unlock Premium")
            Text("Try free for 7 days")
            Text("$0.71/day")
            Toggle("Enable free trial", isOn: $freeTrialToggle)
            Button("Continue") { purchase() }
            Text("No, I don't want to get fit")
        }
    }
}
