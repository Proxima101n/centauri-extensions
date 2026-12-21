package io.github.keiyoushi.gradle.api.dsl

import io.github.keiyoushi.gradle.api.ContentWarning
import io.github.keiyoushi.gradle.internal.addDeeplink
import org.gradle.api.model.ObjectFactory
import org.gradle.api.provider.ListProperty
import org.gradle.api.provider.Property
import org.gradle.kotlin.dsl.newInstance
import javax.inject.Inject

abstract class KeiyoushiExtension @Inject constructor(
    private val objects: ObjectFactory,
) {
    abstract val name: Property<String>
    abstract val className: Property<String>
    abstract val versionCode: Property<Int>

    /**
     * Optional display version (versionName) override, e.g. "1.0".
     * When unset, versionName defaults to "<libVersion>.<versionCode>".
     * The Android versionCode is unaffected and still governs updates.
     */
    abstract val versionName: Property<String>

    /**
     * Optional custom applicationId / package name for the extension APK.
     * When unset, defaults to "eu.kanade.tachiyomi.animeextension.<lang>.<module>".
     * The @Source class package must match this value so the generated
     * ExtensionGenerated class resolves from the manifest metadata.
     */
    abstract val packageName: Property<String>

    abstract val contentWarning: Property<ContentWarning>
    abstract val theme: Property<String>
    abstract val libVersion: Property<String>

    abstract val deeplinks: ListProperty<ExtensionDeeplink>
    abstract val sources: ListProperty<ExtensionSource>

    fun deeplink(block: ExtensionDeeplink.() -> Unit) = addDeeplink(objects, deeplinks, block)

    fun source(block: ExtensionSource.() -> Unit) {
        sources.add(objects.newInstance<ExtensionSource>().apply(block))
    }

    abstract val torrent: Property<Boolean>
}
