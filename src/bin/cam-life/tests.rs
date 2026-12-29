use super::*;
use cam_coprocessor::fixtures::Prefix;
use cam_coprocessor::life::observer;
use cam_coprocessor::search::Catalogue;

#[test]
fn the_two_opening_rule_loses_a_finish_on_a_partly_known_body() {
    let p = Goal::by_id(1130).unwrap().problem();
    let prefix = Prefix::all(&p)
        .into_iter()
        .find(|r| r.history == 2 && r.mask == 204)
        .unwrap();
    let tool = observer(&p, prefix, 132, 2).unwrap();
    let cat = Catalogue::new(&tool).unwrap();
    let (codes, selected) = table::shortlist(&cat);
    assert_eq!(codes, [6798, 6799]);
    assert_eq!(cat.openings().len(), 96);
    assert_eq!(selected.score.key(), [0, 0, -55, -4, -166]);
    let full = cat.best();
    assert_eq!(cam_coprocessor::search::code(&p, full.first.unwrap()), 6113);
    assert_eq!(full.score.key(), [1, 1, -30, -4, -166]);
}

#[test]
fn forgetting_the_response_must_charge_only_the_bodies_that_emitted_the_message() {
    let p = Goal::by_id(901).unwrap().problem();
    let q = Goal::by_id(912).unwrap().problem();
    let plan = table::blank(&p, 255);
    let work = table::replay(&p, 1, 0, 255, &plan);
    assert_eq!(work.map(|t| t.mask), [1, 102, 102, 136, 16, 102, 102, 136]);
    let book = table::Book::solve(&q, &[15, 240, 255]);
    let (a, b) = pairs::evaluate(&work, &book, pairs::Policy::Radius);
    assert_eq!((a.declarations, a.passes), (1, 4));
    assert_eq!(b.declarations, 2);
    assert_eq!(
        book.future[15].declarations + book.future[240].declarations,
        4
    );
}
