import SwiftUI

struct PaywallView: View {
    var body: some View {
        VStack {
            Button(action: close) { Image(systemName: "xmark") }
            Text("Premium - 1 year")
            Text("7-day free trial, then $39.99/year")
            Text("Billed $39.99 per year. Renews automatically until you cancel.")
            Button("Start free trial") { purchase() }
            Button("Restore Purchases") { restore() }
            HStack {
                Link("Terms of Use", destination: termsURL)
                Link("Privacy Policy", destination: privacyURL)
                Link("Refund Policy", destination: refundURL)
                Link("Support", destination: supportURL)
            }
        }
    }
}
