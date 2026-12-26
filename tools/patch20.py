#!/usr/bin/env python3
# Patch 20: JNI crash found by CI emulator run 51410364648.
#
# "JNI DETECTED ERROR IN APPLICATION: a thread (tid ...) is making JNI calls
#  without being attached in call to GetObjectClass"
#
# android_main runs on the native_app_glue thread, which is NOT attached to
# the JVM, and app->activity->env is the UI thread's JNIEnv and must not be
# used from here. getFilesDir() was the first JNI call -> SIGABRT right after
# "getFilesDir...".
#
# Fix: AttachCurrentThread (idempotent) and use the returned env; clear a
# pending NoSuchMethodError if a lookup fails.

path = 'gridlock.cpp'
src = open(path).read()

old = '''  std::string getFilesDir() {
    if (!filesDir.empty()) return filesDir;
    JNIEnv *env = app->activity->env;
    jclass cls = env->GetObjectClass(app->activity->clazz);
    jmethodID mid = env->GetMethodID(cls, "getFilesDir", "()Ljava/io/File;");
    if (!mid) return filesDir;
    jobject file = env->CallObjectMethod(app->activity->clazz, mid);
    if (!file) return filesDir;
    jmethodID gid = env->GetMethodID(env->GetObjectClass(file), "getAbsolutePath", "()Ljava/lang/String;");
    jstring js = (jstring)env->CallObjectMethod(file, gid);
    if (!js) return filesDir;
'''

new = '''  std::string getFilesDir() {
    if (!filesDir.empty()) return filesDir;
    // android_main runs on the glue thread, which is NOT attached to the JVM,
    // and activity->env is the UI thread's JNIEnv. Attach this thread and use
    // our own env (AttachCurrentThread is a no-op if already attached).
    JNIEnv *env = nullptr;
    JavaVM *vm = app->activity->vm;
    if (!vm || vm->AttachCurrentThread(&env, nullptr) != JNI_OK || !env) {
      __android_log_print(ANDROID_LOG_ERROR, "GRIDLOCK02", "AttachCurrentThread failed");
      return filesDir;
    }
    jclass cls = env->GetObjectClass(app->activity->clazz);
    jmethodID mid = env->GetMethodID(cls, "getFilesDir", "()Ljava/io/File;");
    if (!mid) { if (env->ExceptionCheck()) env->ExceptionClear(); return filesDir; }
    jobject file = env->CallObjectMethod(app->activity->clazz, mid);
    if (!file) { if (env->ExceptionCheck()) env->ExceptionClear(); return filesDir; }
    jmethodID gid = env->GetMethodID(env->GetObjectClass(file), "getAbsolutePath", "()Ljava/lang/String;");
    if (!gid) { if (env->ExceptionCheck()) env->ExceptionClear(); return filesDir; }
    jstring js = (jstring)env->CallObjectMethod(file, gid);
    if (!js) { if (env->ExceptionCheck()) env->ExceptionClear(); return filesDir; }
'''

assert src.count(old) == 1, 'anchor not found'
src = src.replace(old, new)
open(path, 'w').write(src)
print('patch20 applied')
