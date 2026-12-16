from database import SessionLocal
from models.user import Parent, Student
from models.academic import AcademicClass, Subject, Chapter
from models.question import Question
from controllers.exam_controller import get_curriculum_for_class, list_active_questions_by_chapter
from controllers.parent_controller import get_parent_subscription_status, create_subscription_order, verify_subscription_payment
from datetime import datetime, timedelta
from fastapi import HTTPException

db = SessionLocal()
try:
    p = db.query(Parent).filter(Parent.email == 'test_expired@example.com').first()
    if not p:
        p = Parent(
            full_name='Expired Parent',
            email='test_expired@example.com',
            hashed_password='xxx',
            subscription_status='TRIAL',
            trial_ends_at=datetime.utcnow() - timedelta(days=2),
            license_seats=2
        )
        db.add(p)
        db.commit()
        db.refresh(p)
    else:
        p.subscription_status = 'TRIAL'
        p.trial_ends_at = datetime.utcnow() - timedelta(days=2)
        db.commit()
    
    cls = db.query(AcademicClass).first()
    s = db.query(Student).filter(Student.parent_id == p.id).first()
    if not s and cls:
        s = Student(
            parent_id=p.id,
            class_id=cls.id,
            name='Test Child',
            username='test_child_exp',
            password_hash='xxx'
        )
        db.add(s)
        db.commit()
        db.refresh(s)

    # 1. Test deck locking for expired student
    decks = get_curriculum_for_class(db, cls.id, student_id=s.id)
    print(f'Decks returned: {len(decks)}')
    for d in decks[:3]:
        print(f"Chapter: {d['chapter_name']}, is_sample: {d.get('is_sample')}, is_locked: {d.get('is_locked')}")
    
    # 2. Test subscription status
    sub_status = get_parent_subscription_status(db, p.id)
    print('Parent subscription status:', sub_status['subscription_status'], 'has_active_access:', sub_status['has_active_access'])
    assert sub_status['has_active_access'] == False

    # 3. Test Razorpay order creation
    order = create_subscription_order(db, p.id, 'MONTHLY', 2)
    print('Razorpay order created:', order['order_id'], 'amount:', order['amount_inr'], 'INR')

    # 4. Test payment verification
    verify_res = verify_subscription_payment(db, p.id, {'seats': 2, 'plan_type': 'MONTHLY'})
    print('Payment verification result:', verify_res['message'])
    
    # 5. Verify decks are now unlocked!
    decks_unlocked = get_curriculum_for_class(db, cls.id, student_id=s.id)
    all_unlocked = all(not d['is_locked'] for d in decks_unlocked)
    print('Are all decks now unlocked after subscription?:', all_unlocked)
    assert all_unlocked == True
    print('ALL BACKEND MILESTONE 2 TESTS PASSED!')
finally:
    db.close()
